from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from datetime import datetime
from typing import List
import json

# ✅ IMPORTS (VERY IMPORTANT)
from database import engine, Base, get_db
from models import User, SearchHistory
from schemas import SearchRequest, SearchResponse, SearchHistoryItem, UserCreate, UserLogin, Token, UserResponse
from auth import (
    get_current_active_user,
    get_password_hash,
    verify_password,
    create_access_token,
)
from scraper import WebScraper
from ai_service import AIService
from pdf_service import PDFService

# ✅ APP INIT
app = FastAPI(title="AI Web Scraping Agent", version="1.0.0")

# ✅ CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ✅ SERVICES
scraper = WebScraper()
ai_service = AIService()
pdf_service = PDFService()

# ✅ MEMORY
session_searches = {}

# ✅ STARTUP
@app.on_event("startup")
async def startup_event():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


# 🔐 AUTH APIS
@app.post("/auth/register", response_model=Token, status_code=status.HTTP_201_CREATED)
@app.post("/api/auth/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register_user(user_data: UserCreate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == user_data.email.lower().strip()))
    existing_user = result.scalar_one_or_none()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    new_user = User(
        name=user_data.name.strip(),
        email=user_data.email.lower().strip(),
        hashed_password=get_password_hash(user_data.password),
    )

    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    access_token = create_access_token(data={"sub": new_user.email})
    return Token(access_token=access_token, token_type="bearer", user=new_user)


@app.post("/auth/login", response_model=Token)
@app.post("/api/auth/login", response_model=Token)
async def login_user(user_data: UserLogin, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == user_data.email.lower().strip()))
    user = result.scalar_one_or_none()

    if not user or not verify_password(user_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    access_token = create_access_token(data={"sub": user.email})
    return Token(access_token=access_token, token_type="bearer", user=user)


@app.get("/auth/me", response_model=UserResponse)
@app.get("/api/auth/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_active_user)):
    return current_user


# 🚀 MAIN SEARCH API (FIXED)
@app.post("/search", response_model=SearchResponse)
@app.post("/api/search", response_model=SearchResponse)
async def perform_search(
    request: SearchRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    topic = request.topic.strip()

    if not topic:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Topic cannot be empty"
        )

    try:
        topic_type = await scraper.classify_topic(topic)

        # 🔥 SCRAPE
        scrape_result = await scraper.scrape_topic(topic)

        # 🔥 ALWAYS RETURN SOMETHING (except shopping no-result flow where explicit UX message is required)
        if (
            not scrape_result or not scrape_result.get("results")
        ) and topic_type != "shopping":
            # No generic fallback - just return empty results
            scrape_result = {
                "results": [],
                "content": "",
                "images": [],
                "sources": [],
                "status_message": f"No results found for '{topic}'",
                "no_results_message": f"Unable to scrape content for '{topic}'. Try a different query or check your internet connection.",
            }

        # 🔥 AI PROCESSING (SAFE)
        try:
            ai_result = await ai_service.process_content(
                scrape_result.get("content", ""),
                topic,
                topic_type,
                scrape_result.get("results", [])
            )
        except Exception as e:
            print("AI failed:", e)
            ai_result = {
                "summary": scrape_result.get("content", "")[:500],
                "sentiment": {
                    "polarity": 0.0,
                    "subjectivity": 0.0,
                    "classification": "Unknown"
                },
                "chart_data": None
            }

        # 🔥 SAVE TO DB
        search_record = SearchHistory(
            user_id=current_user.id,
            topic=topic,
            topic_type=topic_type,
            results=scrape_result.get("results", []),
            summary=ai_result.get("summary", ""),
            sentiment=json.dumps(ai_result.get("sentiment", {})),
            media_files=json.dumps(scrape_result.get("images", [])),
            charts_data=json.dumps(ai_result.get("chart_data"))
            if ai_result.get("chart_data") else None
        )

        db.add(search_record)
        await db.commit()
        await db.refresh(search_record)

        # 🔥 SESSION MEMORY
        if current_user.email not in session_searches:
            session_searches[current_user.email] = []

        session_searches[current_user.email].append({
            "id": search_record.id,
            "topic": topic,
            "timestamp": datetime.now().isoformat()
        })

        # 🔥 FINAL RESPONSE
        return SearchResponse(
            topic=topic,
            topic_type=topic_type,
            results=scrape_result.get("results", []),
            summary=ai_result.get("summary", ""),
            sentiment=ai_result.get("sentiment", {}),
            charts_data=ai_result.get("chart_data"),
            media_files=scrape_result.get("images", []),
            sources=scrape_result.get("sources", []),
            status_message=scrape_result.get("status_message", ""),
            no_results_message=scrape_result.get("no_results_message", ""),
            search_id=search_record.id
        )

    except Exception as e:
        print("SEARCH ERROR:", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@app.get("/search/history", response_model=List[SearchHistoryItem])
@app.get("/api/search/history", response_model=List[SearchHistoryItem])
async def get_search_history(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
    limit: int = 20
):
    result = await db.execute(
        select(SearchHistory)
        .where(SearchHistory.user_id == current_user.id)
        .order_by(desc(SearchHistory.search_date))
        .limit(limit)
    )
    searches = result.scalars().all()
    return searches


@app.get("/search/{search_id}")
@app.get("/api/search/{search_id}")
async def get_search_result(
    search_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(SearchHistory).where(
            SearchHistory.id == search_id,
            SearchHistory.user_id == current_user.id
        )
    )
    search_record = result.scalar_one_or_none()

    if not search_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Search result not found"
        )

    return search_record


# 📄 PDF EXPORT
@app.get("/export/pdf/{search_id}")
@app.get("/api/export/pdf/{search_id}")
async def download_pdf(
    search_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    # Get search result
    result = await db.execute(
        select(SearchHistory).where(
            SearchHistory.id == search_id,
            SearchHistory.user_id == current_user.id
        )
    )
    search_record = result.scalar_one_or_none()

    if not search_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Search result not found"
        )

    def parse_json_field(value, default):
        if value is None:
            return default
        if isinstance(value, str):
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return default
        return value

    # Parse the search data from database fields
    try:
        search_data = {
            "topic": search_record.topic,
            "topic_type": search_record.topic_type,
            "results": parse_json_field(search_record.results, []),
            "summary": search_record.summary,
            "sentiment": parse_json_field(search_record.sentiment, {}),
            "images": parse_json_field(search_record.media_files, []),
            "chart_data": parse_json_field(search_record.charts_data, {}),
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to parse search data: {str(e)}"
        )

    # Generate PDF
    try:
        pdf_bytes = pdf_service.create_pdf(search_data, current_user.name)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"PDF generation failed: {str(e)}"
        )

    # Return PDF as response
    from fastapi.responses import Response
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=research_report_{search_id}.pdf"}
    )


# ❤️ HEALTH CHECK
@app.get("/health")
async def health():
    return {"status": "ok"}
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)