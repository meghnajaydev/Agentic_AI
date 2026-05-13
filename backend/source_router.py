import re
from typing import Dict, List, Optional
from urllib.parse import quote_plus


class SourceRouter:
    def __init__(self):
        self.category_sources = {
            "general": [
                {"name": "wikipedia", "url": "https://en.wikipedia.org/wiki/{query}", "priority": 1},
                {"name": "britannica", "url": "https://www.britannica.com/search?query={query}", "priority": 1},
                {"name": "national_geographic", "url": "https://www.nationalgeographic.com/search?q={query}", "priority": 2},
                {"name": "google_scholar", "url": "https://scholar.google.com/scholar?q={query}", "priority": 3},
            ],
            "courses": [
                {"name": "coursera", "url": "https://www.coursera.org/search?query={query}", "priority": 1},
                {"name": "udemy", "url": "https://www.udemy.com/courses/search/?q={query}", "priority": 1},
                {"name": "youtube", "url": "https://www.youtube.com/results?search_query={query}+course", "priority": 1},
                {"name": "freecodecamp", "url": "https://www.freecodecamp.org/news/search/?query={query}", "priority": 2},
                {"name": "edx", "url": "https://www.edx.org/search?q={query}", "priority": 2},
            ],
            "ecommerce": [
                {"name": "amazon", "url": "https://www.amazon.in/s?k={query}", "priority": 1},
                {"name": "flipkart", "url": "https://www.flipkart.com/search?q={query}", "priority": 1},
                {"name": "myntra", "url": "https://www.myntra.com/{query}", "priority": 2},
                {"name": "meesho", "url": "https://www.meesho.com/search?q={query}", "priority": 2},
                {"name": "snapdeal", "url": "https://www.snapdeal.com/search?keyword={query}", "priority": 3},
            ],
            "coding": [
                {"name": "github", "url": "https://github.com/search?q={query}", "priority": 1},
                {"name": "stackoverflow", "url": "https://stackoverflow.com/search?q={query}", "priority": 1},
                {"name": "freecodecamp", "url": "https://www.freecodecamp.org/news/search/?query={query}", "priority": 1},
                {"name": "medium", "url": "https://medium.com/search?q={query}", "priority": 2},
                {"name": "dev.to", "url": "https://dev.to/search?q={query}", "priority": 2},
            ],
            "news": [
                {"name": "bbc", "url": "https://www.bbc.com/search?q={query}", "priority": 1},
                {"name": "reuters", "url": "https://www.reuters.com/site-search/?query={query}", "priority": 1},
                {"name": "ndtv", "url": "https://www.ndtv.com/search?searchtext={query}", "priority": 1},
                {"name": "google_news", "url": "https://news.google.com/search?q={query}", "priority": 2},
                {"name": "theguardian", "url": "https://www.theguardian.com/uk/search?q={query}", "priority": 3},
            ],
            "finance": [
                {"name": "yahoo_finance", "url": "https://finance.yahoo.com/lookup?s={query}", "priority": 1},
                {"name": "google_finance", "url": "https://www.google.com/search?q={query}+stock", "priority": 1},
                {"name": "marketwatch", "url": "https://www.marketwatch.com/search?q={query}", "priority": 1},
                {"name": "investing", "url": "https://www.investing.com/search/?q={query}", "priority": 2},
                {"name": "bloomberg", "url": "https://www.bloomberg.com/search?query={query}", "priority": 3},
            ],
            "health": [
                {"name": "mayoclinic", "url": "https://www.mayoclinic.org/search/search-results?q={query}", "priority": 1},
                {"name": "webmd", "url": "https://www.webmd.com/search/search_results/default.aspx?query={query}", "priority": 1},
                {"name": "healthline", "url": "https://www.healthline.com/search?q1={query}", "priority": 2},
                {"name": "medlineplus", "url": "https://medlineplus.gov/?query={query}", "priority": 2},
            ],
            "tech": [
                {"name": "techcrunch", "url": "https://techcrunch.com/search/{query}", "priority": 1},
                {"name": "producthunt", "url": "https://www.producthunt.com/search?q={query}", "priority": 1},
                {"name": "futuretools", "url": "https://www.futuretools.io/?s={query}", "priority": 2},
                {"name": "github", "url": "https://github.com/search?q={query}", "priority": 2},
                {"name": "techradar", "url": "https://www.techradar.com/search?searchTerm={query}", "priority": 3},
            ]
        }

        # Special query patterns that override category routing
        self.special_patterns = {
            r"^(what|who|where|when|why|how)\s+is\s+": "general",  # "what is India" -> Wikipedia
            r"\bcourse\b|\blearn\b|\btutorial\b": "courses",
            r"\bbuy\b|\bprice\b|\bunder\b|\bbest\b.*\d+": "ecommerce",  # "best shoes under 2000"
            r"\blatest\b|\bnews\b|\bupdate\b": "news",
            r"\btutorial\b|\bcode\b|\bprogramming\b": "coding",
            r"\bstock\b|\bmarket\b|\bcrypto\b": "finance",
            r"\bpain\b|\bsymptom\b|\btreatment\b": "health",
            r"\bai\b|\btool\b|\bsoftware\b": "tech",
        }

    def detect_special_pattern(self, query: str) -> Optional[str]:
        """Check if query matches special patterns that override category"""
        text = query.lower().strip()
        for pattern, category in self.special_patterns.items():
            if re.search(pattern, text, re.IGNORECASE):
                return category
        return None

    def get_sources_for_category(self, category: str, query: str, max_sources: int = 5) -> List[Dict]:
        """Get relevant sources for a category, formatted with query"""
        sources = self.category_sources.get(category, [])

        # Sort by priority and limit
        sources = sorted(sources, key=lambda x: x["priority"])[:max_sources]

        # Format URLs with encoded query
        formatted_sources = []
        encoded_query = quote_plus(query.replace(" ", "_") if category == "general" else query)

        for source in sources:
            formatted_sources.append({
                "name": source["name"],
                "url": source["url"].format(query=encoded_query),
                "priority": source["priority"],
                "category": category
            })

        return formatted_sources

    def route_query(self, query: str, category: str) -> List[Dict]:
        """Route query to appropriate sources based on category and special patterns"""
        # Check for special patterns that override category
        special_category = self.detect_special_pattern(query)
        if special_category:
            category = special_category

        # Get sources for the determined category
        sources = self.get_sources_for_category(category, query)

        # For general queries starting with "what is", prioritize Wikipedia
        if category == "general" and query.lower().strip().startswith(("what is", "who is", "where is")):
            # Move Wikipedia to front if present
            wiki_sources = [s for s in sources if s["name"] == "wikipedia"]
            other_sources = [s for s in sources if s["name"] != "wikipedia"]
            sources = wiki_sources + other_sources

        return sources