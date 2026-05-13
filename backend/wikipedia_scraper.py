import re
from typing import Dict, List, Optional
from urllib.parse import quote

import wikipedia
from scraper_engine import ScraperEngine


class WikipediaScraper(ScraperEngine):
    def __init__(self):
        super().__init__()
        wikipedia.set_lang("en")

    async def scrape_wikipedia(self, query: str) -> List[Dict]:
        """Scrape Wikipedia for factual queries"""
        try:
            # Clean query for Wikipedia
            clean_query = query.replace("what is", "").replace("who is", "").replace("where is", "").strip()

            # Search for pages
            search_results = wikipedia.search(clean_query, results=3)

            if not search_results:
                return []

            results = []
            for page_title in search_results[:2]:  # Limit to 2 pages
                try:
                    page = wikipedia.page(page_title, auto_suggest=False)

                    # Extract summary and content
                    summary = page.summary[:500]
                    content = page.content[:1500]

                    # Get image if available
                    images = []
                    if page.images:
                        # Filter for relevant images (not icons, flags, etc.)
                        for img_url in page.images[:3]:
                            if any(skip in img_url.lower() for skip in ['logo', 'icon', 'flag', 'map']):
                                continue
                            images.append(img_url)

                    result = {
                        "title": page.title,
                        "description": summary,
                        "content": content,
                        "url": page.url,
                        "images": images,
                        "source": "wikipedia.org",
                        "source_type": "general",
                        "category": "general"
                    }

                    results.append(result)

                except wikipedia.exceptions.DisambiguationError as e:
                    # If disambiguation, take the first option
                    try:
                        page = wikipedia.page(e.options[0], auto_suggest=False)
                        result = {
                            "title": page.title,
                            "description": page.summary[:500],
                            "content": page.content[:1500],
                            "url": page.url,
                            "images": [page.images[0]] if page.images else [],
                            "source": "wikipedia.org",
                            "source_type": "general",
                            "category": "general"
                        }
                        results.append(result)
                    except:
                        continue

                except Exception as e:
                    print(f"Wikipedia scraping failed for {page_title}: {e}")
                    continue

            return results

        except Exception as e:
            print(f"Wikipedia scraping failed: {e}")
            return []