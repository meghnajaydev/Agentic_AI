import asyncio
import random
import re
import time
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from fake_useragent import UserAgent
try:
    from playwright.async_api import async_playwright, Browser, Page
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False


class ScraperEngine:
    def __init__(self):
        self.ua = UserAgent()
        self.max_retries = 3
        self.timeout = 15
        self.js_timeout = 30  # For Playwright

        # Blocked domains
        self.blocked_domains = {
            "linkedin.com", "facebook.com", "instagram.com", "twitter.com", "tiktok.com",
            "youtube.com", "vimeo.com", "dailymotion.com"  # Video sites that might be slow
        }

        # Sites that need Playwright (JS-heavy)
        self.js_sites = {
            "amazon.in", "flipkart.com", "myntra.com", "meesho.com", "snapdeal.com",
            "coursera.org", "udemy.com", "youtube.com", "github.com", "medium.com"
        }

    def _get_random_headers(self) -> Dict[str, str]:
        """Generate random headers to avoid blocking"""
        return {
            "User-Agent": self.ua.random,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Cache-Control": "max-age=0",
        }

    def _is_blocked_domain(self, url: str) -> bool:
        """Check if URL is from a blocked domain"""
        try:
            domain = urlparse(url).netloc.lower()
            return any(blocked in domain for blocked in self.blocked_domains)
        except:
            return False

    def _needs_playwright(self, url: str) -> bool:
        """Check if URL needs Playwright for scraping"""
        try:
            domain = urlparse(url).netloc.lower()
            return any(js_domain in domain for js_domain in self.js_sites)
        except:
            return False

    async def _scrape_with_playwright(self, url: str) -> Optional[str]:
        """Scrape JS-heavy sites with Playwright"""
        if not PLAYWRIGHT_AVAILABLE:
            print("Playwright not available, falling back to requests")
            return None

        browser: Optional[Browser] = None
        page: Optional[Page] = None

        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page(
                    user_agent=self.ua.random,
                    viewport={"width": 1280, "height": 720}
                )

                await page.goto(url, wait_until="networkidle", timeout=self.js_timeout * 1000)

                # Wait a bit for dynamic content
                await page.wait_for_timeout(2000)

                # Scroll down to load more content
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await page.wait_for_timeout(1000)

                content = await page.content()
                return content

        except ImportError:
            print("Playwright not available, falling back to requests")
            return None
        except Exception as e:
            print(f"Playwright scraping failed for {url}: {e}")
            return None
        finally:
            if page:
                await page.close()
            if browser:
                await browser.close()

    def _is_text_html(self, response: requests.Response) -> bool:
        """Return true if the response appears to be HTML/text content."""
        content_type = response.headers.get("Content-Type", "").lower()
        if not content_type:
            return False
        return any(
            valid in content_type
            for valid in ["text/html", "application/xhtml+xml", "application/xml"]
        )

    def _is_readable_text(self, text: str) -> bool:
        """Check if text is mostly readable and not binary garble."""
        if not text or len(text) < 80:
            return False

        replacement_ratio = text.count("�") / len(text)
        noise_chars = sum(1 for ch in text if ord(ch) < 32 and ch not in "\r\n\t")
        noise_ratio = noise_chars / len(text)

        if replacement_ratio > 0.03 or noise_ratio > 0.05:
            return False

        return bool(re.search(r"</?(html|head|body|div|span|p|article|section|header|footer|table|script|style)", text, re.IGNORECASE))

    def _scrape_with_requests(self, url: str) -> Optional[str]:
        """Scrape static sites with requests"""
        for attempt in range(self.max_retries):
            try:
                headers = self._get_random_headers()
                response = requests.get(
                    url,
                    headers=headers,
                    timeout=self.timeout,
                    allow_redirects=True
                )

                if response.status_code == 200:
                    content_type = response.headers.get("Content-Type", "")
                    if content_type and not self._is_text_html(response):
                        print(f"Skipping non-HTML content at {url}: {content_type}")
                        return None

                    if not response.encoding:
                        response.encoding = response.apparent_encoding or "utf-8"

                    html = response.text
                    if not html:
                        return None

                    if not self._is_readable_text(html):
                        print(f"Skipping unreadable content at {url}")
                        return None

                    return html

                # If rate limited, wait and retry
                if response.status_code == 429:
                    wait_time = (attempt + 1) * 2
                    time.sleep(wait_time)
                    continue

            except Exception as e:
                print(f"Requests scraping attempt {attempt + 1} failed for {url}: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(1)

        return None

    async def scrape_url(self, url: str) -> Optional[str]:
        """Scrape a URL using appropriate method"""
        if self._is_blocked_domain(url):
            return None

        if self._needs_playwright(url):
            return await self._scrape_with_playwright(url)
        else:
            # Run requests in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(None, self._scrape_with_requests, url)

    def extract_structured_data(self, html: str, url: str, category: str) -> Dict:
        """Extract structured data based on category"""
        soup = BeautifulSoup(html, 'lxml')

        # Remove unwanted elements
        for tag in soup(["script", "style", "nav", "footer", "header", "aside", "noscript"]):
            tag.decompose()

        base_data = {
            "url": url,
            "title": self._extract_title(soup),
            "content": self._extract_clean_content(soup),
            "description": self._extract_description(soup),
            "images": self._extract_images(soup, url),
            "source": urlparse(url).netloc,
            "category": category
        }

        # Category-specific extraction
        if category == "ecommerce":
            base_data.update(self._extract_product_data(soup, url))
        elif category == "courses":
            base_data.update(self._extract_course_data(soup, url))
        elif category == "news":
            base_data.update(self._extract_news_data(soup, url))
        elif category == "finance":
            base_data.update(self._extract_finance_data(soup, url))
        elif category == "health":
            base_data.update(self._extract_health_data(soup, url))
        elif category == "coding":
            base_data.update(self._extract_coding_data(soup, url))
        elif category == "tech":
            base_data.update(self._extract_tech_data(soup, url))
        else:
            base_data.update(self._extract_general_data(soup, url))

        return base_data

    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract page title"""
        if soup.title and soup.title.string:
            return soup.title.string.strip()
        # Fallback to h1
        h1 = soup.find('h1')
        if h1:
            return h1.get_text(strip=True)
        return "Untitled"

    def _extract_description(self, soup: BeautifulSoup) -> str:
        """Extract page description"""
        # Try meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc and meta_desc.get('content'):
            return meta_desc['content'].strip()

        # Try og:description
        og_desc = soup.find('meta', attrs={'property': 'og:description'})
        if og_desc and og_desc.get('content'):
            return og_desc['content'].strip()

        # Fallback to first paragraph
        p = soup.find('p')
        if p:
            text = p.get_text(strip=True)
            return text[:300] if len(text) > 300 else text

        return ""

    def _clean_text(self, text: str) -> str:
        """Normalize text and remove noise."""
        if not text:
            return ""
        text = re.sub(r"https?://\S+", "", text)
        text = re.sub(r"www\.\S+", "", text)
        text = re.sub(r"[^	\n\r\x20-\x7E\xA0-\uFFFF]", "", text)
        text = re.sub(r"\s{2,}", " ", text)
        return text.strip()

    def _is_spam_text(self, text: str) -> bool:
        text_lower = text.lower()
        spam_terms = [
            "cookie", "privacy", "terms", "login", "signup", "subscribe", "read more",
            "advertisement", "related articles", "related posts", "site navigation", "follow us",
        ]
        if len(text) < 40:
            return True
        if any(term in text_lower for term in spam_terms):
            return True
        if re.search(r"\b(\w{1,2} )+\w{1,2}\b", text_lower) and len(text_lower.split()) < 8:
            return True
        return False

    def _extract_page_text(self, soup: BeautifulSoup) -> List[str]:
        paragraphs = []
        for tag in soup.find_all(["h1", "h2", "h3", "h4", "p"], limit=40):
            text = self._clean_text(tag.get_text(" ", strip=True))
            if not text or self._is_spam_text(text):
                continue
            if re.search(r"https?://|www\.", text):
                continue
            paragraphs.append(text)

        seen = set()
        cleaned = []
        for paragraph in paragraphs:
            if paragraph in seen:
                continue
            seen.add(paragraph)
            cleaned.append(paragraph)
            if len(cleaned) >= 8:
                break
        return cleaned

    def _extract_clean_content(self, soup: BeautifulSoup) -> str:
        text_blocks = self._extract_page_text(soup)
        if text_blocks:
            return "\n\n".join(text_blocks[:4])
        return self._extract_description(soup)

    def _extract_images(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """Extract relevant images"""
        images = []
        for img in soup.find_all('img', src=True)[:8]:
            src = img.get('src', '')
            alt = img.get('alt', '').lower()
            if src.startswith('//'):
                src = f"https:{src}"
            elif src.startswith('/'):
                src = f"https://{urlparse(base_url).netloc}{src}"

            if not src.startswith('http'):
                continue

            if src.endswith(('.svg', '.ico')):
                continue

            if any(skip in (alt + src).lower() for skip in ['logo', 'icon', 'sprite', 'badge', 'avatar', 'spacer']):
                continue

            images.append(src)

        return images

    def _extract_product_data(self, soup: BeautifulSoup, url: str) -> Dict:
        """Extract product-specific data"""
        data = {"price": "", "rating": "", "source_type": "product"}

        # Price extraction
        price_patterns = [
            r'₹\s?[\d,]+(?:\.\d{2})?',
            r'\$\s?[\d,]+(?:\.\d{2})?',
            r'Rs\.?\s?[\d,]+(?:\.\d{2})?'
        ]

        text = soup.get_text()
        for pattern in price_patterns:
            match = re.search(pattern, text)
            if match:
                data["price"] = match.group(0)
                break

        # Rating extraction
        rating_patterns = [
            r'(\d+(?:\.\d)?)\s*(?:out of|/)s?\s*5\s*stars?',
            r'(\d+(?:\.\d)?)\s*stars?',
            r'rating[:\s]+(\d+(?:\.\d)?)'
        ]

        for pattern in rating_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                data["rating"] = match.group(1)
                break

        return data

    def _extract_course_data(self, soup: BeautifulSoup, url: str) -> Dict:
        """Extract course-specific data"""
        data = {"price": "", "rating": "", "instructor": "", "source_type": "course"}

        text = soup.get_text()

        # Price
        price_match = re.search(r'(?:₹|\$|Rs\.?)\s?[\d,]+(?:\.\d{2})?', text)
        if price_match:
            data["price"] = price_match.group(0)

        # Rating
        rating_match = re.search(r'(\d+(?:\.\d)?)\s*(?:out of 5|stars?)', text, re.IGNORECASE)
        if rating_match:
            data["rating"] = rating_match.group(1)

        # Instructor
        instructor_match = re.search(r'(?:Instructor|By|Teacher)[:\s]+([A-Z][A-Za-z\s]{2,30})', text, re.IGNORECASE)
        if instructor_match:
            data["instructor"] = instructor_match.group(1).strip()

        return data

    def _extract_news_data(self, soup: BeautifulSoup, url: str) -> Dict:
        """Extract news-specific data"""
        data = {"published_date": "", "source_type": "news"}

        text = soup.get_text()

        # Date patterns
        date_patterns = [
            r'\b\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4}\b',
            r'\b\d{4}-\d{2}-\d{2}\b',
            r'\b\d{1,2}/\d{1,2}/\d{4}\b'
        ]

        for pattern in date_patterns:
            match = re.search(pattern, text)
            if match:
                data["published_date"] = match.group(0)
                break

        return data

    def _extract_finance_data(self, soup: BeautifulSoup, url: str) -> Dict:
        """Extract finance-specific data"""
        data = {"price": "", "change": "", "source_type": "finance"}

        text = soup.get_text()

        # Price
        price_match = re.search(r'(?:₹|\$|Rs\.?)\s?[\d,]+(?:\.\d{2})?', text)
        if price_match:
            data["price"] = price_match.group(0)

        # Change
        change_match = re.search(r'([+-]?\d+(?:\.\d+)?)\s?%', text)
        if change_match:
            data["change"] = f"{change_match.group(1)}%"

        return data

    def _extract_health_data(self, soup: BeautifulSoup, url: str) -> Dict:
        """Extract health-specific data"""
        data = {"symptoms": "", "treatment": "", "source_type": "medical"}

        text = soup.get_text().lower()

        # Extract sections
        def extract_section(keyword: str) -> str:
            idx = text.find(keyword)
            if idx == -1:
                return ""
            end_idx = text.find('\n\n', idx)
            if end_idx == -1:
                end_idx = idx + 300
            section = text[idx:end_idx].strip()
            return section if len(section) > 20 else ""

        data["symptoms"] = extract_section("symptom") or "Not clearly listed"
        data["treatment"] = extract_section("treatment") or extract_section("therapy") or "Not clearly listed"

        return data

    def _extract_coding_data(self, soup: BeautifulSoup, url: str) -> Dict:
        """Extract coding-specific data"""
        data = {"language": "", "framework": "", "source_type": "code"}

        text = soup.get_text().lower()

        # Common languages/frameworks
        languages = ["python", "javascript", "java", "c++", "c#", "php", "ruby", "go", "rust"]
        frameworks = ["react", "vue", "angular", "django", "flask", "spring", "laravel", "rails"]

        for lang in languages:
            if lang in text:
                data["language"] = lang.title()
                break

        for fw in frameworks:
            if fw in text:
                data["framework"] = fw.title()
                break

        return data

    def _extract_tech_data(self, soup: BeautifulSoup, url: str) -> Dict:
        """Extract tech-specific data"""
        data = {"category": "tech", "source_type": "tech"}

        text = soup.get_text().lower()

        # Try to identify tech category
        if "ai" in text or "artificial intelligence" in text:
            data["tech_category"] = "AI"
        elif "software" in text:
            data["tech_category"] = "Software"
        elif "app" in text:
            data["tech_category"] = "App"
        else:
            data["tech_category"] = "Technology"

        return data

    def _extract_general_data(self, soup: BeautifulSoup, url: str) -> Dict:
        """Extract general data"""
        data = {"source_type": "general"}

        # Get main content
        content_parts = []
        for tag in soup.find_all(['p', 'article', 'div'], class_=re.compile(r'(content|main|body)')):
            text = tag.get_text(strip=True)
            if len(text) > 50:
                content_parts.append(text[:500])

        if content_parts:
            data["content"] = ' '.join(content_parts[:3])

        return data

    async def scrape_multiple_urls(self, urls: List[str], category: str, max_concurrent: int = 3) -> List[Dict]:
        """Scrape multiple URLs concurrently"""
        semaphore = asyncio.Semaphore(max_concurrent)
        results = []

        async def scrape_with_semaphore(url: str) -> Optional[Dict]:
            async with semaphore:
                html = await self.scrape_url(url)
                if html:
                    try:
                        data = self.extract_structured_data(html, url, category)
                        return data
                    except Exception as e:
                        print(f"Failed to extract data from {url}: {e}")
                return None

        tasks = [scrape_with_semaphore(url) for url in urls]
        scraped_results = await asyncio.gather(*tasks, return_exceptions=True)

        for result in scraped_results:
            if isinstance(result, dict) and result:
                results.append(result)

        return results