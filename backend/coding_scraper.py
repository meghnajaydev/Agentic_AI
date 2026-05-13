import re
from typing import Dict, List
from scraper_engine import ScraperEngine


class CodingScraper(ScraperEngine):
    def __init__(self):
        super().__init__()

    def extract_github_data(self, html: str, url: str) -> List[Dict]:
        """Extract repository/tutorial data from GitHub"""
        soup = self._parse_html(html)
        repos = []

        repo_containers = soup.select('.repo-list-item, [data-hydro-click*="repo"]')

        for container in repo_containers[:8]:
            try:
                title_elem = container.select_one('a[href*="/"] h3, .repo-list-name a')
                title = title_elem.get_text(strip=True) if title_elem else ""

                link_elem = container.select_one('a[href*="/"]')
                repo_url = link_elem['href'] if link_elem else ""
                if repo_url.startswith('/'):
                    repo_url = f"https://github.com{repo_url}"

                description_elem = container.select_one('.repo-list-description, p')
                description = description_elem.get_text(strip=True) if description_elem else ""

                language_elem = container.select_one('.repo-list-meta [itemprop="programmingLanguage"]')
                language = language_elem.get_text(strip=True) if language_elem else ""

                stars_elem = container.select_one('.repo-list-stat-item .octicon-star + strong')
                stars = stars_elem.get_text(strip=True) if stars_elem else ""

                if title:
                    repos.append({
                        "title": title,
                        "description": description or f"GitHub repository • {language} • {stars} stars",
                        "url": repo_url,
                        "language": language,
                        "stars": stars,
                        "images": [],  # GitHub repos don't have preview images
                        "source": "github.com",
                        "source_type": "code",
                        "category": "coding"
                    })

            except Exception as e:
                print(f"Error extracting GitHub repo: {e}")
                continue

        return repos

    def extract_stackoverflow_data(self, html: str, url: str) -> List[Dict]:
        """Extract Q&A data from Stack Overflow"""
        soup = self._parse_html(html)
        questions = []

        question_containers = soup.select('.question-summary, [data-questionid]')

        for container in question_containers[:8]:
            try:
                title_elem = container.select_one('h3 a, .question-hyperlink')
                title = title_elem.get_text(strip=True) if title_elem else ""

                link_elem = container.select_one('h3 a, .question-hyperlink')
                question_url = link_elem['href'] if link_elem else ""
                if question_url.startswith('/'):
                    question_url = f"https://stackoverflow.com{question_url}"

                excerpt_elem = container.select_one('.excerpt, .summary')
                excerpt = excerpt_elem.get_text(strip=True) if excerpt_elem else ""

                tags_elem = container.select('.post-tag, .tags a')
                tags = [tag.get_text(strip=True) for tag in tags_elem[:3]]

                votes_elem = container.select_one('.vote-count-post, .votes .mini-counts')
                votes = votes_elem.get_text(strip=True) if votes_elem else ""

                answers_elem = container.select_one('.status strong, .answers .mini-counts')
                answers = answers_elem.get_text(strip=True) if answers_elem else ""

                if title:
                    questions.append({
                        "title": title,
                        "description": excerpt or f"Tags: {', '.join(tags)} • {votes} votes • {answers} answers",
                        "url": question_url,
                        "tags": tags,
                        "votes": votes,
                        "answers": answers,
                        "images": [],
                        "source": "stackoverflow.com",
                        "source_type": "code",
                        "category": "coding"
                    })

            except Exception as e:
                print(f"Error extracting Stack Overflow question: {e}")
                continue

        return questions

    def extract_medium_data(self, html: str, url: str) -> List[Dict]:
        """Extract tutorial data from Medium"""
        soup = self._parse_html(html)
        articles = []

        article_containers = soup.select('.postArticle, [data-post-id], .streamItem')

        for container in article_containers[:8]:
            try:
                title_elem = container.select_one('h3, .graf--title, .postArticle-content h1')
                title = title_elem.get_text(strip=True) if title_elem else ""

                link_elem = container.select_one('a[href]')
                article_url = link_elem['href'] if link_elem else ""
                if article_url.startswith('/'):
                    article_url = f"https://medium.com{article_url}"

                author_elem = container.select_one('.postMetaInline-authorLockup a, .ds-link')
                author = author_elem.get_text(strip=True) if author_elem else ""

                read_time_elem = container.select_one('.readingTime')
                read_time = read_time_elem.get_text(strip=True) if read_time_elem else ""

                subtitle_elem = container.select_one('.postSubtitle, .graf--subtitle')
                subtitle = subtitle_elem.get_text(strip=True) if subtitle_elem else ""

                image_elem = container.select_one('img[src]')
                image = image_elem['src'] if image_elem else ""

                if title:
                    articles.append({
                        "title": title,
                        "description": subtitle or f"By {author} • {read_time}",
                        "url": article_url,
                        "author": author,
                        "read_time": read_time,
                        "image": image,
                        "images": [image] if image else [],
                        "source": "medium.com",
                        "source_type": "code",
                        "category": "coding"
                    })

            except Exception as e:
                print(f"Error extracting Medium article: {e}")
                continue

        return articles

    def _parse_html(self, html: str):
        """Parse HTML with BeautifulSoup"""
        from bs4 import BeautifulSoup
        return BeautifulSoup(html, 'lxml')

    async def scrape_coding_resources(self, query: str, sources: List[Dict]) -> List[Dict]:
        """Scrape coding resources from multiple platforms"""
        all_resources = []

        for source in sources:
            try:
                html = await self.scrape_url(source["url"])
                if not html:
                    continue

                if "github.com" in source["url"]:
                    resources = self.extract_github_data(html, source["url"])
                elif "stackoverflow.com" in source["url"]:
                    resources = self.extract_stackoverflow_data(html, source["url"])
                elif "medium.com" in source["url"]:
                    resources = self.extract_medium_data(html, source["url"])
                else:
                    # Generic coding resource extraction
                    resources = self.extract_structured_data(html, source["url"], "coding")
                    resources = [resources] if resources else []

                all_resources.extend(resources)

            except Exception as e:
                print(f"Failed to scrape {source['url']}: {e}")
                continue

        # Remove duplicates based on title
        seen_titles = set()
        unique_resources = []

        for resource in all_resources:
            title = resource.get("title", "").lower().strip()
            if title and title not in seen_titles:
                seen_titles.add(title)
                unique_resources.append(resource)

        # Sort by relevance (GitHub repos first, then articles, then Q&A)
        def get_relevance_score(resource):
            source = resource.get("source", "")
            if "github.com" in source:
                return 3
            elif "medium.com" in source:
                return 2
            elif "stackoverflow.com" in source:
                return 1
            else:
                return 0

        unique_resources.sort(key=get_relevance_score, reverse=True)

        return unique_resources[:10]  # Limit results