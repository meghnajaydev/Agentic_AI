import re
from typing import Dict, List
from scraper_engine import ScraperEngine


class EcommerceScraper(ScraperEngine):
    def __init__(self):
        super().__init__()

    def extract_amazon_data(self, html: str, url: str) -> List[Dict]:
        """Extract product data from Amazon"""
        soup = self._parse_html(html)
        products = []

        product_containers = soup.select('.s-result-item, [data-component-type="s-search-result"]')

        for container in product_containers[:8]:
            try:
                title_elem = container.select_one('h2 a, .a-text-normal')
                title = title_elem.get_text(strip=True) if title_elem else ""

                link_elem = container.select_one('h2 a[href], .a-link-normal[href]')
                product_url = link_elem['href'] if link_elem else ""
                if product_url.startswith('/'):
                    product_url = f"https://www.amazon.in{product_url}"

                price_elem = container.select_one('.a-price-whole, .a-price .a-offscreen')
                price = ""
                if price_elem:
                    price_text = price_elem.get_text(strip=True)
                    price = f"₹{price_text}"

                rating_elem = container.select_one('.a-icon-alt')
                rating = ""
                if rating_elem:
                    rating_text = rating_elem.get_text(strip=True)
                    rating_match = re.search(r'(\d+(?:\.\d)?)', rating_text)
                    if rating_match:
                        rating = rating_match.group(1)

                image_elem = container.select_one('img[src]')
                image = image_elem['src'] if image_elem else ""

                if title and price:
                    products.append({
                        "title": title,
                        "description": f"Price: {price} | Rating: {rating or 'N/A'}",
                        "url": product_url,
                        "price": price,
                        "rating": rating,
                        "image": image,
                        "images": [image] if image else [],
                        "source": "amazon.in",
                        "source_type": "product",
                        "category": "ecommerce"
                    })

            except Exception as e:
                print(f"Error extracting Amazon product: {e}")
                continue

        return products

    def extract_flipkart_data(self, html: str, url: str) -> List[Dict]:
        """Extract product data from Flipkart"""
        soup = self._parse_html(html)
        products = []

        product_containers = soup.select('._1AtVbE, [data-id]')

        for container in product_containers[:8]:
            try:
                title_elem = container.select_one('a[title], ._4rR01T')
                title = title_elem.get('title') or title_elem.get_text(strip=True) if title_elem else ""

                link_elem = container.select_one('a[href]')
                product_url = link_elem['href'] if link_elem else ""
                if product_url.startswith('/'):
                    product_url = f"https://www.flipkart.com{product_url}"

                price_elem = container.select_one('._30jeq3')
                price = price_elem.get_text(strip=True) if price_elem else ""

                rating_elem = container.select_one('._3LWZlK')
                rating = rating_elem.get_text(strip=True) if rating_elem else ""

                image_elem = container.select_one('img[src]')
                image = image_elem['src'] if image_elem else ""

                if title and price:
                    products.append({
                        "title": title,
                        "description": f"Price: {price} | Rating: {rating or 'N/A'}",
                        "url": product_url,
                        "price": price,
                        "rating": rating,
                        "image": image,
                        "images": [image] if image else [],
                        "source": "flipkart.com",
                        "source_type": "product",
                        "category": "ecommerce"
                    })

            except Exception as e:
                print(f"Error extracting Flipkart product: {e}")
                continue

        return products

    def extract_myntra_data(self, html: str, url: str) -> List[Dict]:
        """Extract product data from Myntra"""
        soup = self._parse_html(html)
        products = []

        product_containers = soup.select('.product-base, [data-product-id]')

        for container in product_containers[:8]:
            try:
                title_elem = container.select_one('.product-product, .product-title')
                title = title_elem.get_text(strip=True) if title_elem else ""

                brand_elem = container.select_one('.product-brand, .product-brand-name')
                brand = brand_elem.get_text(strip=True) if brand_elem else ""

                link_elem = container.select_one('a[href]')
                product_url = link_elem['href'] if link_elem else ""
                if product_url.startswith('/'):
                    product_url = f"https://www.myntra.com{product_url}"

                price_elem = container.select_one('.product-price, .product-discountedPrice')
                price = price_elem.get_text(strip=True) if price_elem else ""

                rating_elem = container.select_one('.product-ratings, .rating')
                rating = rating_elem.get_text(strip=True) if rating_elem else ""

                image_elem = container.select_one('img[src]')
                image = image_elem['src'] if image_elem else ""

                full_title = f"{brand} {title}".strip() if brand else title

                if full_title and price:
                    products.append({
                        "title": full_title,
                        "description": f"Price: {price} | Rating: {rating or 'N/A'}",
                        "url": product_url,
                        "price": price,
                        "rating": rating,
                        "image": image,
                        "images": [image] if image else [],
                        "source": "myntra.com",
                        "source_type": "product",
                        "category": "ecommerce"
                    })

            except Exception as e:
                print(f"Error extracting Myntra product: {e}")
                continue

        return products

    def _parse_html(self, html: str):
        """Parse HTML with BeautifulSoup"""
        from bs4 import BeautifulSoup
        return BeautifulSoup(html, 'lxml')

    async def scrape_products(self, query: str, sources: List[Dict]) -> List[Dict]:
        """Scrape product data from multiple ecommerce platforms"""
        all_products = []

        for source in sources:
            try:
                html = await self.scrape_url(source["url"])
                if not html:
                    continue

                if "amazon.in" in source["url"]:
                    products = self.extract_amazon_data(html, source["url"])
                elif "flipkart.com" in source["url"]:
                    products = self.extract_flipkart_data(html, source["url"])
                elif "myntra.com" in source["url"]:
                    products = self.extract_myntra_data(html, source["url"])
                else:
                    # Generic product extraction
                    products = self.extract_structured_data(html, source["url"], "ecommerce")
                    products = [products] if products else []

                all_products.extend(products)

            except Exception as e:
                print(f"Failed to scrape {source['url']}: {e}")
                continue

        # Remove duplicates and sort by price (if available)
        seen_titles = set()
        unique_products = []

        for product in all_products:
            title = product.get("title", "").lower().strip()
            if title and title not in seen_titles:
                seen_titles.add(title)
                unique_products.append(product)

        # Sort by price if prices are available
        def get_price_value(product):
            price_str = product.get("price", "")
            match = re.search(r'₹?\s?([\d,]+(?:\.\d{2})?)', price_str)
            return float(match.group(1).replace(',', '')) if match else float('inf')

        unique_products.sort(key=get_price_value)

        return unique_products[:12]  # Limit results