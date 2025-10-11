# News collection (no LLM)
import logging
import asyncio
import aiohttp
import json
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from urllib.parse import urlparse

from ..core.config import settings
from ..services.cache import cache_manager
from ..services.news_apis import NewsAPIService, RSSService
from ..utils.logger import logger

class NewsCollectorAgent:
    """News collection agent that fetches articles from multiple sources"""
    
    def __init__(self):
        self.news_api_service = NewsAPIService()
        self.rss_service = RSSService()
        self.collection_strategies = {
            "balanced": {"newsapi_weight": 0.7, "rss_weight": 0.3},
            "comprehensive": {"newsapi_weight": 0.5, "rss_weight": 0.5},
            "fast": {"newsapi_weight": 0.9, "rss_weight": 0.1}
        }
    
    async def collect_news(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Main news collection method with better category focus"""
        try:
            categories = state.get("categories", ["technology"])
            max_articles = state.get("max_articles", 20)
            user_prefs = state.get("user_preferences", {})
            
            # [OK] IMPROVEMENT: Prioritize primary category
            primary_category = categories[0] if categories else "technology"
            secondary_categories = categories[1:] if len(categories) > 1 else []
            
            # Calculate article distribution
            primary_count = int(max_articles * 0.7)  # 70% to primary category
            secondary_count = max_articles - primary_count
            
            # Check cache first
            cached_articles = await self._get_cached_articles(categories, max_articles)
            if cached_articles and len(cached_articles) >= max_articles * 0.5:
                logger.info(f"[CACHE] Using {len(cached_articles)} cached articles")
                state["raw_articles"] = cached_articles
                state["collection_source"] = "cache"
                return state
            
            # Collect primary category articles first
            primary_articles = await self._fetch_category_with_focus(primary_category, primary_count)
            
            # Then collect secondary categories
            secondary_articles = []
            if secondary_categories and secondary_count > 0:
                for category in secondary_categories:
                    category_articles = await self._fetch_category_with_focus(category, secondary_count // len(secondary_categories))
                    secondary_articles.extend(category_articles)
            
            # Combine and deduplicate
            all_articles = primary_articles + secondary_articles
            
            # If no articles from APIs, use cache if available
            if not all_articles and cached_articles:
                logger.info("[RETRY] No new articles found, using cached articles")
                all_articles = cached_articles
            
            unique_articles = await self._deduplicate_articles(all_articles)
            
            # Ensure primary category dominance
            final_articles = self._prioritize_primary_category(unique_articles, primary_category, max_articles)
            
            # Cache the results if we have new articles
            if final_articles and final_articles != cached_articles:
                await self._cache_articles(categories, final_articles)
            
            # Update state with improved metrics
            state["raw_articles"] = final_articles
            state["collection_metrics"] = {
                "total_collected": len(all_articles),
                "unique_articles": len(unique_articles),
                "final_count": len(final_articles),
                "primary_category": primary_category,
                "primary_count": len([a for a in final_articles if a.get('category') == primary_category]),
                "secondary_count": len([a for a in final_articles if a.get('category') != primary_category])
            }
            
            logger.info(f"[OK] News Collector: Collected {len(final_articles)} articles ({state['collection_metrics']['primary_count']} primary)")
            return state
            
        except Exception as e:
            logger.error(f"[ERROR] News Collector: Collection failed: {str(e)}")
            state.setdefault("collection_errors", []).append(f"Collection failed: {str(e)}")
            # Try to use cache as fallback
            cached_articles = await self._get_cached_articles(
                state.get("categories", ["technology"]),
                state.get("max_articles", 20)
            )
            if cached_articles:
                state["raw_articles"] = cached_articles
                state["collection_source"] = "cache_fallback"
                logger.info(f"[RETRY] Using {len(cached_articles)} cached articles as fallback")
            return state
    
    async def _fetch_category_with_focus(self, category: str, max_articles: int) -> List[Dict]:
        """Fetch articles for a specific category with focused strategy"""
        try:
            # Determine collection strategy based on category
            strategy = self._get_category_strategy(category)
            collection_config = self.collection_strategies.get(strategy, self.collection_strategies["balanced"])
            
            newsapi_articles = []
            rss_articles = []
            
            # Parallel collection from different sources
            try:
                newsapi_task = self.news_api_service.fetch_articles(
                    categories=[category],
                    max_articles=int(max_articles * collection_config["newsapi_weight"])
                )
                
                rss_task = self.rss_service.fetch_articles(
                    categories=[category],
                    max_articles=int(max_articles * collection_config["rss_weight"])
                )
                
                newsapi_articles, rss_articles = await asyncio.gather(
                    newsapi_task, rss_task, return_exceptions=True
                )
                
                # Handle exceptions from gather
                if isinstance(newsapi_articles, Exception):
                    logger.warning(f"NewsAPI failed for {category}: {str(newsapi_articles)}")
                    newsapi_articles = []
                if isinstance(rss_articles, Exception):
                    logger.warning(f"RSS collection failed for {category}: {str(rss_articles)}")
                    rss_articles = []
                    
            except Exception as e:
                logger.error(f"Parallel collection failed for {category}: {str(e)}")
            
            # Combine articles and ensure category is set
            all_articles = newsapi_articles + rss_articles
            for article in all_articles:
                article['category'] = category
            
            return all_articles[:max_articles]
            
        except Exception as e:
            logger.error(f"Category-focused collection failed for {category}: {str(e)}")
            return []
    
    def _get_category_strategy(self, category: str) -> str:
        """Determine collection strategy based on category"""
        strategy_map = {
            "technology": "balanced",
            "politics": "comprehensive", 
            "business": "balanced",
            "entertainment": "fast",
            "sports": "fast",
            "science": "comprehensive"
        }
        return strategy_map.get(category, "balanced")
    
    def _prioritize_primary_category(self, articles: List[Dict], primary_category: str, max_articles: int) -> List[Dict]:
        """Ensure primary category articles are prioritized in final selection"""
        try:
            primary_articles = []
            secondary_articles = []
            
            for article in articles:
                if article.get('category') == primary_category:
                    primary_articles.append(article)
                else:
                    secondary_articles.append(article)
            
            # Ensure we have at least 60% primary category articles
            target_primary = min(len(primary_articles), int(max_articles * 0.6))
            target_secondary = max_articles - target_primary
            
            # If we don't have enough primary articles, take all we have
            if len(primary_articles) < target_primary:
                target_primary = len(primary_articles)
                target_secondary = max_articles - target_primary
            
            final_articles = primary_articles[:target_primary] + secondary_articles[:target_secondary]
            
            logger.info(f"[METRICS] Category prioritization: {len(primary_articles)} primary, {len(secondary_articles)} secondary -> {len(final_articles)} final")
            return final_articles
            
        except Exception as e:
            logger.warning(f"Category prioritization failed: {str(e)}")
            return articles[:max_articles]  # Fallback to simple limit
    
    async def process_articles(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Process and clean collected articles"""
        try:
            logger.info("[PROCESS] News Collector: Processing articles")
            
            raw_articles = state.get("raw_articles", [])
            if not raw_articles:
                logger.warning("[WARNING] No articles to process")
                state["processed_articles"] = []
                return state
            
            processed_articles = []
            processing_errors = []
            
            for i, article in enumerate(raw_articles):
                try:
                    processed_article = await self._process_single_article(article)
                    if processed_article:
                        processed_articles.append(processed_article)
                    else:
                        processing_errors.append(f"Article {i}: Failed to process")
                except Exception as e:
                    processing_errors.append(f"Article {i}: Processing error - {str(e)}")
                    logger.warning(f"Article {i} processing failed: {str(e)}")
            
            # Add metadata
            processing_metrics = {
                "total_processed": len(processed_articles),
                "processing_errors": len(processing_errors),
                "success_rate": len(processed_articles) / len(raw_articles) if raw_articles else 0
            }
            
            state["processed_articles"] = processed_articles
            state["processing_errors"] = processing_errors
            state["processing_metrics"] = processing_metrics
            
            logger.info(f"[OK] News Collector: Processed {len(processed_articles)} articles")
            return state
            
        except Exception as e:
            logger.error(f"[ERROR] News Collector: Article processing failed: {str(e)}")
            state.setdefault("processing_errors", []).append(f"Processing failed: {str(e)}")
            # Pass through raw articles if processing fails
            state["processed_articles"] = state.get("raw_articles", [])
            return state

    async def _process_single_article(self, article: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process a single article - PRESERVE URL AT ALL COSTS"""
        try:
            # [OK] Get URL FIRST before any validation
            original_url = article.get("url", "")
            
            # Required fields validation (but don't require URL)
            if not article.get("title") or not article.get("content"):
                logger.warning(f"Skipping article - missing title or content. URL: {original_url}")
                return None
            
            # [OK] Create processed article WITH URL
            processed = {
                "id": self._generate_article_id(article),
                "title": self._clean_text(article["title"]),
                "content": self._clean_text(article["content"]),
                "source": article.get("source", "unknown"),
                "url": original_url,  # [OK] PRESERVE ORIGINAL URL
                "published_at": self._parse_date(article.get("published_at")),
                "category": article.get("category", "general"),
                "author": article.get("author", ""),
                "image_url": article.get("image_url", ""),
                "language": article.get("language", "en"),
                "collected_at": datetime.now().isoformat()
            }
            
            # Add content analysis
            content_analysis = await self._analyze_content(processed["content"])
            processed.update(content_analysis)
            
            # [OK] Relax quality checks - don't reject based on URL
            if processed["content_length"] < 50:  # Reduced from 100
                logger.warning(f"Article too short but keeping: {processed.get('title', 'No title')}")
                # Still return it - let summarizer decide
                return processed
                
            if processed["readability_score"] < 0.2:  # Reduced from 0.3
                logger.warning(f"Article complex but keeping: {processed.get('title', 'No title')}")
                # Still return it - let summarizer decide
            
            logger.info(f"[OK] Processed article with URL: {original_url[:50]}...")
            return processed
            
        except Exception as e:
            logger.error(f"Single article processing failed: {str(e)}")
            # Even on error, try to return basic article with URL
            try:
                return {
                    "id": self._generate_article_id(article),
                    "title": article.get("title", ""),
                    "content": article.get("content", ""),
                    "source": article.get("source", "unknown"),
                    "url": article.get("url", ""),
                    "category": article.get("category", "general"),
                    "collected_at": datetime.now().isoformat()
                }
            except:
                return None
    
    async def _analyze_content(self, content: str) -> Dict[str, Any]:
        """Analyze article content for quality and characteristics"""
        try:
            words = content.split()
            sentences = content.split('. ')
            
            # Basic readability metrics (simplified)
            avg_sentence_length = len(words) / len(sentences) if sentences else 0
            avg_word_length = sum(len(word) for word in words) / len(words) if words else 0
            
            # Simplified readability score (higher is better)
            readability_score = max(0, min(1, 1 - (avg_sentence_length / 50)))
            
            return {
                "content_length": len(content),
                "word_count": len(words),
                "sentence_count": len(sentences),
                "avg_sentence_length": avg_sentence_length,
                "avg_word_length": avg_word_length,
                "readability_score": readability_score,
                "has_quotes": '"' in content or "'" in content,
                "has_statistics": any(char.isdigit() for char in content)
            }
        except Exception as e:
            logger.warning(f"Content analysis failed: {str(e)}")
            return {
                "content_length": len(content),
                "word_count": len(content.split()),
                "readability_score": 0.5,
                "analysis_failed": True
            }
    
    async def _deduplicate_articles(self, articles: List[Dict]) -> List[Dict]:
        """Remove duplicate articles based on content similarity"""
        try:
            unique_articles = []
            seen_titles = set()
            seen_content_hashes = set()
            
            for article in articles:
                if not article.get("title") or not article.get("content"):
                    continue
                
                # Normalize title for comparison
                normalized_title = self._normalize_text(article["title"])
                content_hash = hash(self._normalize_text(article["content"][:500]))  # First 500 chars
                
                # Check for duplicates
                is_duplicate = (
                    normalized_title in seen_titles or
                    content_hash in seen_content_hashes
                )
                
                if not is_duplicate:
                    unique_articles.append(article)
                    seen_titles.add(normalized_title)
                    seen_content_hashes.add(content_hash)
            
            return unique_articles
            
        except Exception as e:
            logger.error(f"Deduplication failed: {str(e)}")
            return articles  # Return original list if deduplication fails
    
    async def _get_cached_articles(self, categories: List[str], max_articles: int) -> List[Dict]:
        """Get cached articles for categories"""
        try:
            cached_articles = []
            for category in categories:
                cache_key = f"articles_{category}_{datetime.now().strftime('%Y%m%d')}"
                articles = await cache_manager.get("news_articles", cache_key)
                if articles:
                    cached_articles.extend(articles)
            
            # Return limited number of cached articles
            return cached_articles[:max_articles]
            
        except Exception as e:
            logger.warning(f"Cache retrieval failed: {str(e)}")
            return []
    
    async def _cache_articles(self, categories: List[str], articles: List[Dict]):
        """Cache articles by category"""
        try:
            # Group articles by category
            articles_by_category = {}
            for article in articles:
                category = article.get("category", "general")
                if category not in articles_by_category:
                    articles_by_category[category] = []
                articles_by_category[category].append(article)
            
            # Cache each category separately
            for category, category_articles in articles_by_category.items():
                cache_key = f"articles_{category}_{datetime.now().strftime('%Y%m%d')}"
                await cache_manager.set("news_articles", cache_key, category_articles, ttl_hours=6)  # 6 hours TTL
            
            logger.info(f"[CACHE] Cached articles for categories: {list(articles_by_category.keys())}")
            
        except Exception as e:
            logger.warning(f"Cache storage failed: {str(e)}")
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        if not text:
            return ""
        
        # Remove extra whitespace
        text = ' '.join(text.split())
        
        # Remove common HTML artifacts
        replacements = {
            '&nbsp;': ' ',
            '&amp;': '&',
            '&lt;': '<',
            '&gt;': '>',
            '&quot;': '"',
            '&#39;': "'"
        }
        
        for old, new in replacements.items():
            text = text.replace(old, new)
        
        return text.strip()
    
    def _normalize_text(self, text: str) -> str:
        """Normalize text for comparison (lowercase, remove punctuation)"""
        import re
        text = text.lower()
        text = re.sub(r'[^\w\s]', '', text)  # Remove punctuation
        return ' '.join(text.split())  # Remove extra whitespace
    
    def _parse_date(self, date_str: Any) -> str:
        """Parse and normalize date string"""
        if not date_str:
            return datetime.now().isoformat()
        
        try:
            if isinstance(date_str, datetime):
                return date_str.isoformat()
            
            # Try common date formats
            date_formats = [
                "%Y-%m-%dT%H:%M:%SZ",
                "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%d",
                "%d/%m/%Y"
            ]
            
            for fmt in date_formats:
                try:
                    dt = datetime.strptime(str(date_str), fmt)
                    return dt.isoformat()
                except ValueError:
                    continue
            
            # Fallback to current time
            return datetime.now().isoformat()
            
        except Exception:
            return datetime.now().isoformat()
    
    def _generate_article_id(self, article: Dict[str, Any]) -> str:
        """Generate unique article ID"""
        import hashlib
        
        content = f"{article.get('title', '')}{article.get('url', '')}{article.get('published_at', '')}"
        return hashlib.md5(content.encode()).hexdigest()[:16]

# Global news collector instance
news_collector = NewsCollectorAgent()