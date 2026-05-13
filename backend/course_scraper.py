import re
from typing import Dict, List
from scraper_engine import ScraperEngine


class CourseScraper(ScraperEngine):
    def __init__(self):
        super().__init__()

    def extract_coursera_data(self, html: str, url: str) -> List[Dict]:
        """Extract course data from Coursera"""
        soup = self._parse_html(html)
        courses = []

        # Coursera course cards
        course_cards = soup.select('[data-testid="course-card"], .css-1m7q3nj, .ais-InfiniteHits-item')

        for card in course_cards[:5]:
            try:
                title_elem = card.select_one('h3, .card-title, [data-testid="course-card-title"]')
                title = title_elem.get_text(strip=True) if title_elem else ""

                link_elem = card.select_one('a[href]')
                course_url = link_elem['href'] if link_elem else ""
                if course_url.startswith('/'):
                    course_url = f"https://www.coursera.org{course_url}"

                rating_elem = card.select_one('.ratings-text, .css-1m7q3nj .rating, [data-testid="rating"]')
                rating = ""
                if rating_elem:
                    rating_text = rating_elem.get_text(strip=True)
                    rating_match = re.search(r'(\d+(?:\.\d)?)', rating_text)
                    if rating_match:
                        rating = rating_match.group(1)

                instructor_elem = card.select_one('.instructor, .partner-name, [data-testid="partner-name"]')
                instructor = instructor_elem.get_text(strip=True) if instructor_elem else ""

                price_elem = card.select_one('.price, .css-1m7q3nj .price, [data-testid="price"]')
                price = price_elem.get_text(strip=True) if price_elem else ""

                image_elem = card.select_one('img[src]')
                image = image_elem['src'] if image_elem else ""

                if title:
                    courses.append({
                        "title": title,
                        "description": f"Course by {instructor}" if instructor else "Online Course",
                        "url": course_url,
                        "price": price,
                        "rating": rating,
                        "instructor": instructor,
                        "image": image,
                        "images": [image] if image else [],
                        "source": "coursera.org",
                        "source_type": "course",
                        "category": "courses"
                    })

            except Exception as e:
                print(f"Error extracting Coursera course: {e}")
                continue

        return courses

    def extract_udemy_data(self, html: str, url: str) -> List[Dict]:
        """Extract course data from Udemy"""
        soup = self._parse_html(html)
        courses = []

        course_cards = soup.select('.course-card, .card, [data-purpose="course-card"]')

        for card in course_cards[:5]:
            try:
                title_elem = card.select_one('h3, .course-title, [data-purpose="course-title"]')
                title = title_elem.get_text(strip=True) if title_elem else ""

                link_elem = card.select_one('a[href]')
                course_url = link_elem['href'] if link_elem else ""
                if course_url.startswith('/'):
                    course_url = f"https://www.udemy.com{course_url}"

                rating_elem = card.select_one('.rating, .star-rating, [data-purpose="rating"]')
                rating = ""
                if rating_elem:
                    rating_text = rating_elem.get_text(strip=True)
                    rating_match = re.search(r'(\d+(?:\.\d)?)', rating_text)
                    if rating_match:
                        rating = rating_match.group(1)

                instructor_elem = card.select_one('.instructor, .course-instructor, [data-purpose="instructor"]')
                instructor = instructor_elem.get_text(strip=True) if instructor_elem else ""

                price_elem = card.select_one('.price, .course-price, [data-purpose="price"]')
                price = price_elem.get_text(strip=True) if price_elem else ""

                image_elem = card.select_one('img[src]')
                image = image_elem['src'] if image_elem else ""

                if title:
                    courses.append({
                        "title": title,
                        "description": f"Course by {instructor}" if instructor else "Online Course",
                        "url": course_url,
                        "price": price,
                        "rating": rating,
                        "instructor": instructor,
                        "image": image,
                        "images": [image] if image else [],
                        "source": "udemy.com",
                        "source_type": "course",
                        "category": "courses"
                    })

            except Exception as e:
                print(f"Error extracting Udemy course: {e}")
                continue

        return courses

    def extract_youtube_data(self, html: str, url: str) -> List[Dict]:
        """Extract tutorial data from YouTube"""
        soup = self._parse_html(html)
        tutorials = []

        video_cards = soup.select('ytd-video-renderer, #contents ytd-rich-item-renderer')

        for card in video_cards[:5]:
            try:
                title_elem = card.select_one('#video-title, [href*="watch"]')
                title = title_elem.get_text(strip=True) if title_elem else ""

                link_elem = card.select_one('a[href*="watch"]')
                video_url = f"https://www.youtube.com{link_elem['href']}" if link_elem else ""

                channel_elem = card.select_one('#channel-name, .ytd-channel-name, [href*="/channel/"]')
                channel = channel_elem.get_text(strip=True) if channel_elem else ""

                views_elem = card.select_one('#metadata-line span:first-child, .ytd-video-meta-block')
                views = views_elem.get_text(strip=True) if views_elem else ""

                duration_elem = card.select_one('#overlays ytd-thumbnail-overlay-time-status-renderer')
                duration = duration_elem.get_text(strip=True) if duration_elem else ""

                thumbnail_elem = card.select_one('img[src]')
                thumbnail = thumbnail_elem['src'] if thumbnail_elem else ""

                if title:
                    tutorials.append({
                        "title": title,
                        "description": f"Tutorial by {channel} • {views} • {duration}",
                        "url": video_url,
                        "instructor": channel,
                        "image": thumbnail,
                        "images": [thumbnail] if thumbnail else [],
                        "source": "youtube.com",
                        "source_type": "course",
                        "category": "courses"
                    })

            except Exception as e:
                print(f"Error extracting YouTube tutorial: {e}")
                continue

        return tutorials

    def _parse_html(self, html: str):
        """Parse HTML with BeautifulSoup"""
        from bs4 import BeautifulSoup
        return BeautifulSoup(html, 'lxml')

    async def scrape_courses(self, query: str, sources: List[Dict]) -> List[Dict]:
        """Scrape course data from multiple platforms"""
        all_courses = []

        for source in sources:
            try:
                html = await self.scrape_url(source["url"])
                if not html:
                    continue

                if "coursera.org" in source["url"]:
                    courses = self.extract_coursera_data(html, source["url"])
                elif "udemy.com" in source["url"]:
                    courses = self.extract_udemy_data(html, source["url"])
                elif "youtube.com" in source["url"]:
                    courses = self.extract_youtube_data(html, source["url"])
                else:
                    # Generic course extraction
                    courses = self.extract_structured_data(html, source["url"], "courses")
                    courses = [courses] if courses else []

                all_courses.extend(courses)

            except Exception as e:
                print(f"Failed to scrape {source['url']}: {e}")
                continue

        # Remove duplicates based on title
        seen_titles = set()
        unique_courses = []
        for course in all_courses:
            title = course.get("title", "").lower().strip()
            if title and title not in seen_titles:
                seen_titles.add(title)
                unique_courses.append(course)

        return unique_courses[:10]  # Limit results