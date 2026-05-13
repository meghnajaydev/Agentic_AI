
from groq import Groq
from textblob import TextBlob
from typing import Dict, Optional, List
import asyncio
import re
from collections import Counter
from config import settings


class AIService:
    def __init__(self):
        self.client = Groq(api_key=settings.GROQ_API_KEY) if settings.GROQ_API_KEY != "your_groq_api_key_here" else None

    async def generate_summary(self, content: str, topic: str, topic_type: str = "general") -> str:
        """Generate AI summary using Groq API"""
        if not self.client:
            return self._generate_fallback_summary(content, topic, topic_type)

        short_content = content[:3000]
        prompt = f"""You are a research analyst that distills web content into concise, actionable summaries.

Topic: {topic}
Category: {topic_type}

Content:
{short_content}

Write a summary using your own words. Include:
- a concise overview
- key insights or trends
- any risks or opportunities
- recommendations or practical advice
- a brief conclusion

If the content is technical, focus on what matters to someone researching this topic. Do not copy raw text verbatim.

Format the response in clear paragraphs and bullet points."""

        if topic_type == "finance":
            prompt += "\n\nFor finance topics, also include outlook, sentiment, and top risk factors."
        elif topic_type == "news":
            prompt += "\n\nFor news topics, include the latest developments, impact, and what to watch next."
        elif topic_type == "health":
            prompt += "\n\nFor health topics, highlight symptoms, treatment insights, and evidence-based guidance."
        elif topic_type == "courses":
            prompt += "\n\nFor course topics, mention learning paths, recommended resources, and practical use cases."

        try:
            response = await self.client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful research assistant that summarizes information clearly and accurately."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.6,
                max_tokens=900
            )
            summary_text = response.choices[0].message.content
            if not summary_text or len(summary_text.strip()) < 50:
                return self._generate_fallback_summary(content, topic, topic_type)
            return summary_text
        except Exception:
            return self._generate_fallback_summary(content, topic, topic_type)

    def analyze_sentiment(self, content: str) -> Dict:
        """Analyze sentiment of the content"""
        try:
            blob = TextBlob(content)
            polarity = blob.sentiment.polarity
            subjectivity = blob.sentiment.subjectivity
            
            if polarity > 0.1:
                classification = "Positive"
            elif polarity < -0.1:
                classification = "Negative"
            else:
                classification = "Neutral"
            
            return {
                "polarity": round(polarity, 3),
                "subjectivity": round(subjectivity, 3),
                "classification": classification
            }
        except Exception as e:
            return {
                "polarity": 0.0,
                "subjectivity": 0.0,
                "classification": "Unknown"
            }

    def _generate_fallback_summary(self, content: str, topic: str, topic_type: str) -> str:
        """Create a simple fallback summary when AI summarization is unavailable."""
        trimmed = content.strip().replace("\n", " ")
        summary = [f"Topic: {topic}"]

        if topic_type == "finance":
            summary.append("Outlook: Review the latest figures for trends, price action, and risk exposures.")
            summary.append("Key points: financial performance, market sentiment, and up/downside factors.")
        elif topic_type == "news":
            summary.append("Latest developments: concise update on the main story and its impact.")
            summary.append("Focus: background, consequences, and what to watch next.")
        elif topic_type == "health":
            summary.append("Focus on symptoms, treatments, and evidence-based guidance.")
            summary.append("Key points: main condition, common interventions, and practical advice.")
        elif topic_type == "courses":
            summary.append("Learning path: core topics, recommended resources, and practical use cases.")
            summary.append("Key points: format, audience, and outcomes.")
        else:
            summary.append("Overview: a clear explanation of the topic and why it matters.")
            summary.append("Key points: main concepts, benefits, and important details.")

        if trimmed:
            summary.append(f"Source note: pulled from scraped content, first 240 characters: {trimmed[:240]}...")

        return "\n\n".join(summary)

    def _to_float(self, value: str) -> Optional[float]:
        try:
            cleaned = re.sub(r"[^\d.]", "", value or "")
            if not cleaned:
                return None
            return float(cleaned)
        except Exception:
            return None

    def _extract_finance_chart_data(self, content: str, results: List[Dict]) -> Optional[Dict]:
        full_text = "\n".join([content] + [item.get("content", "") for item in results])

        # Date + value pairs (e.g., Jan 120, 2026-01-10 102.5)
        date_value_matches = re.findall(
            r"\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s*\d{0,4}|\d{4}-\d{2}-\d{2})\b[^\d₹$]{0,20}(?:₹|\$|INR|USD)?\s?([\d,]+(?:\.\d+)?)",
            full_text,
            flags=re.IGNORECASE,
        )

        # Any monetary prices
        price_matches = re.findall(r"(?:₹|\$|INR|USD)\s?([\d,]+(?:\.\d+)?)", full_text, flags=re.IGNORECASE)

        # Percentage changes
        pct_matches = re.findall(r"([+-]?\d+(?:\.\d+)?)\s?%", full_text)

        line_data = []
        for name, val in date_value_matches[:16]:
            parsed = self._to_float(val)
            if parsed is not None:
                line_data.append({"name": str(name).strip(), "value": round(parsed, 2)})

        if not line_data:
            for idx, val in enumerate(price_matches[:12], start=1):
                parsed = self._to_float(val)
                if parsed is not None:
                    line_data.append({"name": f"P{idx}", "value": round(parsed, 2)})

        comparison_data = []
        # compare first values per source, if available
        for idx, item in enumerate(results[:10], start=1):
            src_text = item.get("content", "")
            src_price = re.search(r"(?:₹|\$|INR|USD)\s?([\d,]+(?:\.\d+)?)", src_text, flags=re.IGNORECASE)
            if not src_price:
                continue
            parsed = self._to_float(src_price.group(1))
            if parsed is None:
                continue
            label = item.get("title", f"Source {idx}")
            comparison_data.append({"name": label[:28], "value": round(parsed, 2)})

        if not comparison_data:
            for idx, val in enumerate(price_matches[:8], start=1):
                parsed = self._to_float(val)
                if parsed is not None:
                    comparison_data.append({"name": f"Value {idx}", "value": round(parsed, 2)})

        pct_data = []
        for idx, pct in enumerate(pct_matches[:10], start=1):
            parsed = self._to_float(pct)
            if parsed is not None:
                pct_data.append({"name": f"Change {idx}", "value": round(parsed, 2)})

        if not line_data and not comparison_data and not pct_data:
            return None

        return {
            "topic_kind": "finance",
            "line_chart": {
                "title": "Price Trend",
                "x_label": "Time",
                "y_label": "Price",
                "data": line_data,
            },
            "bar_chart": {
                "title": "Price Comparison",
                "x_label": "Sources",
                "y_label": "Price",
                "data": comparison_data or pct_data,
            },
        }

    def _extract_medical_chart_data(self, content: str, results: List[Dict]) -> Optional[Dict]:
        full_text = "\n".join([content] + [item.get("content", "") for item in results]).lower()

        symptom_terms = [
            "pain", "fever", "cough", "fatigue", "headache", "nausea", "dizziness", "swelling",
            "vomiting", "chills", "rash", "anxiety", "depression", "insomnia",
        ]
        treatment_terms = [
            "medication", "therapy", "surgery", "exercise", "rest", "diet", "physiotherapy",
            "antibiotics", "painkiller", "counseling", "vaccination",
        ]

        symptom_data = []
        for symptom in symptom_terms:
            count = len(re.findall(rf"\b{re.escape(symptom)}\b", full_text))
            if count > 0:
                symptom_data.append({"name": symptom.title(), "value": count})

        treatment_data = []
        for treatment in treatment_terms:
            count = len(re.findall(rf"\b{re.escape(treatment)}\b", full_text))
            if count > 0:
                treatment_data.append({"name": treatment.title(), "value": count})

        # If success rates are present, prefer them for pie chart
        success_rates = re.findall(
            r"([A-Za-z][A-Za-z\-\s]{2,30})[^%\n]{0,20}([1-9]\d?(?:\.\d+)?)\s?%\s*(?:success|effective|efficacy)",
            full_text,
            flags=re.IGNORECASE,
        )
        success_data = []
        for treatment_name, pct in success_rates[:8]:
            parsed = self._to_float(pct)
            if parsed is not None:
                success_data.append({"name": treatment_name.strip().title()[:28], "value": round(parsed, 2)})

        if not symptom_data and not treatment_data and not success_data:
            return None

        return {
            "topic_kind": "medical",
            "bar_chart": {
                "title": "Symptom Frequency",
                "x_label": "Symptoms",
                "y_label": "Mentions",
                "data": sorted(symptom_data, key=lambda x: x["value"], reverse=True)[:10],
            },
            "pie_chart": {
                "title": "Treatment Distribution",
                "data": success_data or sorted(treatment_data, key=lambda x: x["value"], reverse=True)[:8],
            },
        }

    def _extract_general_chart_data(self, content: str, results: List[Dict]) -> Optional[Dict]:
        full_text = " ".join([content] + [item.get("content", "") for item in results]).lower()
        words = re.findall(r"[a-z]{4,}", full_text)
        stop_words = {
            "that", "this", "with", "from", "have", "were", "they", "their", "about", "would",
            "there", "which", "when", "what", "where", "into", "also", "than", "them", "more",
        }
        filtered = [w for w in words if w not in stop_words]
        word_freq = Counter(filtered).most_common(12)
        word_data = [{"name": w, "value": c} for w, c in word_freq]

        sentiment_data = []
        for idx, item in enumerate(results[:12], start=1):
            txt = item.get("content", "")
            if not txt:
                continue
            polarity = TextBlob(txt[:1200]).sentiment.polarity
            source_label = item.get("title", f"Source {idx}")[:24]
            sentiment_data.append({"name": source_label, "value": round(polarity, 3)})

        if not word_data and not sentiment_data:
            return None

        return {
            "topic_kind": "general",
            "bar_chart": {
                "title": "Top Word Frequency",
                "x_label": "Words",
                "y_label": "Count",
                "data": word_data,
            },
            "line_chart": {
                "title": "Sentiment Over Sources",
                "x_label": "Sources",
                "y_label": "Polarity",
                "data": sentiment_data,
            },
        }

    def generate_chart_data(self, topic_type: str, content: str, results: List[Dict]) -> Optional[Dict]:
        if topic_type == "finance":
            return self._extract_finance_chart_data(content, results)
        if topic_type == "medical":
            return self._extract_medical_chart_data(content, results)
        if topic_type in {"general", "news", "tech", "courses"}:
            return self._extract_general_chart_data(content, results)
        return None

    def generate_shopping_summary(self, topic: str, products: List[Dict]) -> str:
        """Create deterministic shopping summary from scraped products only."""
        if not products:
            return (
                f"No products were found for '{topic}'. "
                "Try a different keyword, brand name, or broader product category."
            )

        priced_products = []
        for item in products:
            price_text = (item.get("price") or "").strip()
            cleaned = "".join(ch for ch in price_text if ch.isdigit() or ch == ".")
            price_value = float(cleaned) if cleaned else None
            if price_value is not None:
                priced_products.append((price_value, item))

        lines = [f"Products found for '{topic}':"]
        for idx, item in enumerate(products[:10], start=1):
            title = item.get("title", "Unnamed product")
            platform = item.get("platform", "Unknown source")
            price = item.get("price", "Price not listed") or "Price not listed"
            rating = item.get("rating", "N/A") or "N/A"
            lines.append(f"{idx}. {title} | {platform} | {price} | Rating: {rating}")

        if priced_products:
            priced_products.sort(key=lambda x: x[0])
            best_price, best_item = priced_products[0]
            highest_price, _ = priced_products[-1]
            diff = max(highest_price - best_price, 0)
            lines.append("\nPrice comparison across websites:")
            lines.append(
                f"Best deal: {best_item.get('title', 'Product')} on {best_item.get('platform', 'unknown')} at {best_item.get('price', f'₹{best_price:.2f}')}."
            )
            lines.append(f"Potential savings vs highest listed option: ₹{diff:.2f}")
        else:
            lines.append("\nPrice comparison unavailable because no numeric prices were extracted.")

        lines.append("\nOnly scraped products are included. No products were inferred or generated.")
        return "\n".join(lines)

    async def process_content(self, content: str, topic: str, topic_type: str, results: Optional[List[Dict]] = None) -> Dict:
        """Process content with AI services"""
        results = results or []

        if topic_type == "shopping":
            summary = self.generate_shopping_summary(topic, results)
            return {
                "summary": summary,
                "sentiment": {
                    "polarity": 0.0,
                    "subjectivity": 0.0,
                    "classification": "Neutral"
                },
                "chart_data": None
            }

        # Only generate AI summary if we have actual scraped results
        if not results:
            return {
                "summary": "No content available for analysis.",
                "sentiment": {
                    "polarity": 0.0,
                    "subjectivity": 0.0,
                    "classification": "Unknown"
                },
                "chart_data": None
            }

        summary_task = self.generate_summary(content, topic, topic_type)
        sentiment_result = self.analyze_sentiment(content)
        
        summary = await summary_task
        
        chart_data = self.generate_chart_data(topic_type, content, results)
        
        return {
            "summary": summary,
            "sentiment": sentiment_result,
            "chart_data": chart_data
        }