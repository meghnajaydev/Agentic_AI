import re
from typing import Dict, List
from groq import Groq
from config import settings


class QueryClassifier:
    def __init__(self):
        self.client = Groq(api_key=settings.GROQ_API_KEY) if settings.GROQ_API_KEY != "your_groq_api_key_here" else None

        # Keyword-based classification as fallback
        self.keyword_categories = {
            "general": ["what is", "who is", "where is", "when", "why", "how"],
            "courses": ["course", "learn", "tutorial", "certification", "training", "study", "class", "lesson"],
            "ecommerce": ["buy", "price", "under", "cheap", "best", "product", "mobile", "laptop", "shoes", "dress", "shirt", "amazon", "flipkart", "myntra", "meesho", "snapdeal"],
            "coding": ["code", "programming", "github", "stackoverflow", "tutorial", "framework", "library", "api"],
            "news": ["latest", "news", "today", "current", "update", "breaking", "2024", "2025", "2026"],
            "finance": ["stock", "market", "share", "crypto", "bitcoin", "investment", "price", "forex", "trading"],
            "health": ["pain", "symptom", "disease", "medicine", "doctor", "treatment", "health", "medical"],
            "tech": ["ai", "software", "app", "tool", "platform", "startup", "innovation"]
        }

    def classify_with_keywords(self, query: str) -> str:
        """Fallback keyword-based classification"""
        text = query.lower().strip()
        words = re.findall(r"[a-z0-9]+", text)

        scores = {}
        for category, keywords in self.keyword_categories.items():
            score = 0
            for kw in keywords:
                if kw in text or kw in words:
                    score += 1
            scores[category] = score

        # Special priority rules
        if any(w in words for w in ["what", "who", "where", "when", "why", "how"]) and "is" in words:
            scores["general"] += 2

        if any(w in words for w in ["course", "learn", "tutorial"]):
            scores["courses"] += 2

        if any(w in words for w in ["buy", "best", "under", "cheap", "price"]):
            scores["ecommerce"] += 2

        if any(w in words for w in ["latest", "news", "update"]):
            scores["news"] += 2

        if any(w in words for w in ["code", "programming", "github"]):
            scores["coding"] += 2

        # Return highest scoring category
        if scores:
            return max(scores.items(), key=lambda x: x[1])[0]

        return "general"

    async def classify_with_ai(self, query: str) -> str:
        """AI-powered classification using Groq"""
        if not self.client:
            return self.classify_with_keywords(query)

        prompt = f"""Classify the following search query into one of these categories:
- general (factual questions like "what is India", "who invented electricity")
- courses (learning content like "Python tutorial", "best data science courses")
- ecommerce (shopping like "best shoes under 2000", "iPhone price")
- coding (programming related like "React tutorial", "GitHub repos")
- news (current events like "latest AI news", "Tesla stock update")
- finance (financial data like "bitcoin price", "stock market trends")
- health (medical info like "treatment for headache", "symptoms of flu")
- tech (technology like "best AI tools", "new software releases")

Query: "{query}"

Return only the category name in lowercase, nothing else."""

        try:
            import asyncio
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.1,
                    max_tokens=20
                )
            )
            category = response.choices[0].message.content.strip().lower()

            # Validate the response is a valid category
            valid_categories = ["general", "courses", "ecommerce", "coding", "news", "finance", "health", "tech"]
            if category in valid_categories:
                return category

        except Exception as e:
            print(f"AI classification failed: {e}")

        # Fallback to keyword classification
        return self.classify_with_keywords(query)

    def get_category_keywords(self, category: str) -> List[str]:
        """Get keywords for a category"""
        return self.keyword_categories.get(category, [])