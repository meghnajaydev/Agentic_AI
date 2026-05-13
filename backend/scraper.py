import os
from typing import Dict, List

import requests

from query_classifier import QueryClassifier
from source_router import SourceRouter
from scraper_engine import ScraperEngine
from wikipedia_scraper import WikipediaScraper
from course_scraper import CourseScraper
from ecommerce_scraper import EcommerceScraper
from news_scraper import NewsScraper
from coding_scraper import CodingScraper


class WebScraper:
    def __init__(self):
        self.classifier = QueryClassifier()
        self.router = SourceRouter()
        self.engine = ScraperEngine()

        # Specialized scrapers
        self.wikipedia_scraper = WikipediaScraper()
        self.course_scraper = CourseScraper()
        self.ecommerce_scraper = EcommerceScraper()
        self.news_scraper = NewsScraper()
        self.coding_scraper = CodingScraper()

        # Fallback search engine scraping
        self.max_search_urls = 20
        self.max_scrape_urls = 30
        self.min_results = 5

    async def classify_topic(self, topic: str) -> str:
        """Classify query using AI-powered classifier"""
        return await self.classifier.classify_with_ai(topic)

    def get_search_urls(self, topic: str, topic_type: str = "web") -> Dict:
        """Get search URLs using Serper API (legacy method)"""
        try:
            api_key = os.getenv("SERPER_API_KEY")
            if not api_key:
                return {"urls": [], "direct_results": [], "images": []}

            headers = {
                "X-API-KEY": api_key,
                "Content-Type": "application/json"
            }
            payload = {"q": topic, "num": 20}
            response = requests.post(
                "https://google.serper.dev/search",
                headers=headers,
                json=payload,
                timeout=15
            )
            data = response.json()

            urls = []
            direct_results = []
            images = [img.get("imageUrl", "") for img in data.get("images", []) if img.get("imageUrl")]

            answer = data.get("answerBox", {})
            if answer:
                direct_results.append({
                    "url": answer.get("link", ""),
                    "title": answer.get("title", topic),
                    "content": answer.get("answer", "") or answer.get("snippet", ""),
                    "images": [],
                    "source_type": topic_type,
                })

            knowledge_graph = data.get("knowledgeGraph", {})
            if knowledge_graph:
                kg_parts = [
                    knowledge_graph.get("title", ""),
                    knowledge_graph.get("type", ""),
                    knowledge_graph.get("description", ""),
                ]
                attributes = knowledge_graph.get("attributes", {}) or {}
                if attributes:
                    kg_parts.extend([f"{k}: {v}" for k, v in attributes.items()])

                direct_results.append({
                    "url": knowledge_graph.get("website", knowledge_graph.get("descriptionLink", "")),
                    "title": knowledge_graph.get("title", f"{topic} - Knowledge Graph"),
                    "content": " | ".join([part for part in kg_parts if part]),
                    "images": [knowledge_graph.get("imageUrl")] if knowledge_graph.get("imageUrl") else [],
                    "source_type": topic_type,
                })

            for result in data.get("organic", []):
                url = result.get("link", "")
                if url and url.startswith("http"):
                    urls.append(url)

            return {"urls": urls, "direct_results": direct_results, "images": images}
        except Exception as e:
            print(f"Serper error: {e}")
            return {"urls": [], "direct_results": [], "images": []}

    async def get_wikipedia_content(self, topic: str) -> str:
        """Get Wikipedia content (legacy method)"""
        return await self.wikipedia_scraper.scrape_wikipedia(topic)

    async def scrape_topic(self, topic: str) -> Dict:
        """Main scraping method using modular architecture"""
        # Classify query
        topic_type = await self.classifier.classify_with_ai(topic)

        # Route to appropriate sources
        sources = self.router.route_query(topic, topic_type)

        results = []
        images = []
        sources_used = []

        async def append_results(items):
            for item in items:
                if item and isinstance(item, dict):
                    results.append(item)
                    sources_used.append(item.get("url", ""))

        if topic_type == "general":
            wiki_results = await self.wikipedia_scraper.scrape_wikipedia(topic)
            await append_results(wiki_results)

            if not results:
                general_sources = self.router.get_sources_for_category("general", topic, max_sources=4)
                general_results = await self.engine.scrape_multiple_urls(
                    [s["url"] for s in general_sources], topic_type, max_concurrent=3
                )
                await append_results(general_results)

        elif topic_type == "courses":
            course_results = await self.course_scraper.scrape_courses(topic, sources)
            await append_results(course_results)

        elif topic_type == "ecommerce":
            product_results = await self.ecommerce_scraper.scrape_products(topic, sources)
            await append_results(product_results)

        elif topic_type == "news":
            news_results = await self.news_scraper.scrape_news(topic, sources)
            await append_results(news_results)

        elif topic_type == "coding":
            coding_results = await self.coding_scraper.scrape_coding_resources(topic, sources)
            await append_results(coding_results)

        else:
            general_results = await self.engine.scrape_multiple_urls(
                [s["url"] for s in sources], topic_type, max_concurrent=3
            )
            await append_results(general_results)

        # If no results, try fallback scraping
        if not results:
            wiki_results = await self.wikipedia_scraper.scrape_wikipedia(topic)
            await append_results(wiki_results)

        if not results:
            fallback_sources = self.router.get_sources_for_category("general", topic, max_sources=4)
            fallback_urls = [s["url"] for s in fallback_sources if s.get("url")]
            fallback_results = await self.engine.scrape_multiple_urls(
                fallback_urls, topic_type, max_concurrent=2
            )
            await append_results(fallback_results)

        if not results:
            serper_data = self.get_search_urls(topic, topic_type)
            fallback_urls = serper_data.get("urls", [])[:5]
            fallback_results = await self.engine.scrape_multiple_urls(
                fallback_urls, topic_type, max_concurrent=2
            )
            await append_results(fallback_results)

        if not results:
            results.append({
                "title": topic,
                "description": "Unable to scrape extractable content from the selected sources. Try a broader query or different phrasing.",
                "content": "",
                "url": "",
                "images": [],
                "source": "fallback",
                "category": topic_type,
            })

        # Extract images from results
                # Extract images from results safely
        for result in results:
            result.setdefault("content", result.get("description", ""))
            result.setdefault("url", "")
            result.setdefault("title", "Untitled")

            result_images = result.get("images", []) or []
            if result.get("image"):
                result_images.append(result.get("image"))

            result["images"] = list(dict.fromkeys(result_images))[:5]
            images.extend(result["images"])

        images = list(dict.fromkeys(images))[:12]

        merged_content = "\n\n".join([
            r.get("content", r.get("description", ""))
            for r in results
            if r.get("content") or r.get("description")
        ])

        return {
            "topic": topic,
            "topic_type": topic_type,
            "results": results,
            "images": images,
            "sources": [s for s in sources_used if s],
            "content": merged_content,
            "status_message": f"Scraped {len(results)} results from {len(sources_used)} sources",
            "no_results_message": "" if results else "No extractable content was found.",
        }