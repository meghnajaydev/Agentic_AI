import re
from datetime import datetime
from typing import Dict, List
from scraper_engine import ScraperEngine


class NewsScraper(ScraperEngine):
    def __init__(self):
        super().__init__()

    def extract_google_news_data(self, html: str, url: str) -> List[Dict]:
        """Extract news data from Google News"""
        soup = self._parse_html(html)
        news_items = []

        article_containers = soup.select('.NiLAwe, [jscontroller="MCLx6c"]')

        for container in article_containers[:8]:
            try:
                title_elem = container.select_one('h3, .ipQwMb a')
                title = title_elem.get_text(strip=True) if title_elem else ""

                link_elem = container.select_one('a[href]')
                article_url = link_elem['href'] if link_elem else ""
                if article_url.startswith('./'):
                    article_url = f"https://news.google.com{article_url[1:]}"

                source_elem = container.select_one('.wEwyrc, .CNPpZc')
                source = source_elem.get_text(strip=True) if source_elem else ""

                time_elem = container.select_one('.WW6dff, time')
                published_time = time_elem.get_text(strip=True) if time_elem else ""

                summary_elem = container.select_one('.GI74Re, .xBbh9')
                summary = summary_elem.get_text(strip=True) if summary_elem else ""

                if title:
                    news_items.append({
                        "title": title,
                        "description": summary or f"News from {source}",
                        "url": article_url,
                        "source": source or "Google News",
                        "published_date": published_time,
                        "images": [],  # Google News doesn't show images in search results
                        "source_type": "news",
                        "category": "news"
                    })

            except Exception as e:
                print(f"Error extracting Google News item: {e}")
                continue

        return news_items

    def extract_bbc_data(self, html: str, url: str) -> List[Dict]:
        """Extract news data from BBC"""
        soup = self._parse_html(html)
        news_items = []

        article_containers = soup.select('.gs-c-promo, [data-entityid]')

        for container in article_containers[:8]:
            try:
                title_elem = container.select_one('h3, .gs-c-promo-heading')
                title = title_elem.get_text(strip=True) if title_elem else ""

                link_elem = container.select_one('a[href]')
                article_url = link_elem['href'] if link_elem else ""
                if article_url.startswith('/'):
                    article_url = f"https://www.bbc.com{article_url}"

                summary_elem = container.select_one('.gs-c-promo-summary, .lx-stream-post-body')
                summary = summary_elem.get_text(strip=True) if summary_elem else ""

                time_elem = container.select_one('time, .gs-c-timestamp')
                published_time = time_elem.get_text(strip=True) if time_elem else ""

                image_elem = container.select_one('img[src]')
                image = image_elem['src'] if image_elem else ""

                if title:
                    news_items.append({
                        "title": title,
                        "description": summary,
                        "url": article_url,
                        "source": "bbc.com",
                        "published_date": published_time,
                        "image": image,
                        "images": [image] if image else [],
                        "source_type": "news",
                        "category": "news"
                    })

            except Exception as e:
                print(f"Error extracting BBC news: {e}")
                continue

        return news_items

    def extract_ndtv_data(self, html: str, url: str) -> List[Dict]:
        """Extract news data from NDTV"""
        soup = self._parse_html(html)
        news_items = []

        article_containers = soup.select('.news_Itm, .news-item')

        for container in article_containers[:8]:
            try:
                title_elem = container.select_one('h2, .newsHdng, .news_heading')
                title = title_elem.get_text(strip=True) if title_elem else ""

                link_elem = container.select_one('a[href]')
                article_url = link_elem['href'] if link_elem else ""
                if article_url.startswith('/'):
                    article_url = f"https://www.ndtv.com{article_url}"

                summary_elem = container.select_one('.newsCont, .news_story')
                summary = summary_elem.get_text(strip=True) if summary_elem else ""

                time_elem = container.select_one('.posted-by, .dateline')
                published_time = time_elem.get_text(strip=True) if time_elem else ""

                image_elem = container.select_one('img[src]')
                image = image_elem['src'] if image_elem else ""

                if title:
                    news_items.append({
                        "title": title,
                        "description": summary,
                        "url": article_url,
                        "source": "ndtv.com",
                        "published_date": published_time,
                        "image": image,
                        "images": [image] if image else [],
                        "source_type": "news",
                        "category": "news"
                    })

            except Exception as e:
                print(f"Error extracting NDTV news: {e}")
                continue

        return news_items

    def _parse_html(self, html: str):
        """Parse HTML with BeautifulSoup"""
        from bs4 import BeautifulSoup
        return BeautifulSoup(html, 'lxml')

    async def scrape_news(self, query: str, sources: List[Dict]) -> List[Dict]:
        """Scrape news data from multiple platforms"""
        all_news = []

        for source in sources:
            try:
                html = await self.scrape_url(source["url"])
                if not html:
                    continue

                if "news.google.com" in source["url"]:
                    news = self.extract_google_news_data(html, source["url"])
                elif "bbc.com" in source["url"]:
                    news = self.extract_bbc_data(html, source["url"])
                elif "ndtv.com" in source["url"]:
                    news = self.extract_ndtv_data(html, source["url"])
                else:
                    # Generic news extraction
                    news = self.extract_structured_data(html, source["url"], "news")
                    news = [news] if news else []

                all_news.extend(news)

            except Exception as e:
                print(f"Failed to scrape {source['url']}: {e}")
                continue

        # Remove duplicates based on title
        seen_titles = set()
        unique_news = []

        for item in all_news:
            title = item.get("title", "").lower().strip()
            if title and title not in seen_titles:
                seen_titles.add(title)
                unique_news.append(item)

        # Sort by date if available (most recent first)
        def get_date_sort_key(item):
            date_str = item.get("published_date", "")
            try:
                # Try to parse various date formats
                if "ago" in date_str.lower():
                    return datetime.now()  # Recent
                elif re.search(r'\d{1,2}\s+\w+\s+\d{4}', date_str):
                    return datetime.strptime(date_str, "%d %b %Y")
                elif re.search(r'\d{4}-\d{2}-\d{2}', date_str):
                    return datetime.strptime(date_str, "%Y-%m-%d")
                else:
                    return datetime.min  # Old date
            except:
                return datetime.min

        unique_news.sort(key=get_date_sort_key, reverse=True)

        return unique_news[:10]  # Limit results