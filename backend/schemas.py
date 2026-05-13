from pydantic import BaseModel, EmailStr
from typing import Optional, List, Dict, Any
from datetime import datetime


# Auth Schemas
class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse


class TokenData(BaseModel):
    email: Optional[str] = None


# Search Schemas
class SearchRequest(BaseModel):
    topic: str


class SearchResult(BaseModel):
    url: Optional[str] = ""
    title: Optional[str] = ""
    content: Optional[str] = ""

    images: Optional[List[str]] = []
    source_type: Optional[str] = "general"

    price: Optional[str] = ""
    rating: Optional[str] = ""

    image: Optional[str] = ""
    platform: Optional[str] = ""

    instructor: Optional[str] = ""

    headline: Optional[str] = ""
    summary: Optional[str] = ""
    published_date: Optional[str] = ""

    symptoms: Optional[str] = ""
    causes: Optional[str] = ""
    treatment: Optional[str] = ""

    change: Optional[str] = ""

    description: Optional[str] = ""

    chart_data: Optional[Dict[str, Any]] = None

class ChartData(BaseModel):
    topic_kind: Optional[str] = "general"
    line_chart: Optional[Dict[str, Any]] = None
    bar_chart: Optional[Dict[str, Any]] = None
    pie_chart: Optional[Dict[str, Any]] = None


class SentimentAnalysis(BaseModel):
    polarity: float
    subjectivity: float
    classification: str


class ScrapingProgress(BaseModel):
    current_site: str
    progress: int
    total_sites: int
    status: str


class SearchResponse(BaseModel):
    topic: str
    topic_type: str
    results: List[SearchResult]
    summary: str
    sentiment: SentimentAnalysis
    charts_data: Optional[ChartData] = None
    media_files: List[str]
    sources: List[str]
    status_message: Optional[str] = ""
    no_results_message: Optional[str] = ""
    search_id: Optional[int] = None


class SearchHistoryItem(BaseModel):
    id: int
    topic: str
    search_date: datetime
    topic_type: str
    is_successful: bool

    class Config:
        from_attributes = True


# Email Schema
class EmailRequest(BaseModel):
    search_id: int
    recipient_email: Optional[EmailStr] = None