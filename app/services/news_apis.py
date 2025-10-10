# # News API integrations
# import logging
# import aiohttp
# import asyncio
# from typing import Dict, List, Any, Optional
# from datetime import datetime, timedelta
# import json
# import html 
# import re 

# from ..core.config import settings
# from ..utils.logger import logger

# class NewsAPIService:
#     """Service for fetching news from NewsAPI"""
    
#     def __init__(self):
#         self.base_url = "https://newsapi.org/v2"
#         self.api_key = settings.NEWS_API_KEY
#         self.session = None
    
#     async def _ensure_session(self):
#         """Ensure aiohttp session exists"""
#         if self.session is None or self.session.closed:
#             timeout = aiohttp.ClientTimeout(total=settings.REQUEST_TIMEOUT)
#             self.session = aiohttp.ClientSession(timeout=timeout)
    
#     async def fetch_articles(self, categories: List[str], max_articles: int = 20) -> List[Dict[str, Any]]:
#         """Fetch articles from NewsAPI with proper category assignment"""
#         try:
#             await self._ensure_session()
            
#             all_articles = []
#             articles_per_category = max(1, max_articles // len(categories)) if categories else max_articles
            
#             for category in categories:
#                 try:
#                     articles = await self._fetch_category_articles(category, articles_per_category)
#                     # ✅ FIX: Ensure each article has the correct category
#                     for article in articles:
#                         article['category'] = category  # Explicitly set category
#                     all_articles.extend(articles)
                    
#                     # Respect rate limits
#                     await asyncio.sleep(0.1)
                    
#                 except Exception as e:
#                     logger.error(f"NewsAPI category {category} failed: {str(e)}")
#                     continue
            
#             # Limit total articles
#             return all_articles[:max_articles]
            
#         except Exception as e:
#             logger.error(f"NewsAPI fetch failed: {str(e)}")
#             return []
#         finally:
#             await self._close_session()
    
#     async def _fetch_category_articles(self, category: str, max_articles: int) -> List[Dict[str, Any]]:
#         """Fetch articles for a specific category"""
#         try:
#             # Calculate date range (last 24 hours)
#             from_date = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
            
#             params = {
#                 'apiKey': self.api_key,
#                 'category': category,
#                 'pageSize': min(max_articles, 50),  # NewsAPI max is 100
#                 'from': from_date,
#                 'language': 'en',
#                 'sortBy': 'publishedAt'
#             }
            
#             url = f"{self.base_url}/top-headlines"
            
#             async with self.session.get(url, params=params) as response:
#                 if response.status == 200:
#                     data = await response.json()
#                     articles = data.get('articles', [])
                    
#                     # Transform to our format
#                     transformed_articles = []
#                     for article in articles:
#                         transformed = self._transform_newsapi_article(article, category)
#                         if transformed:
#                             transformed_articles.append(transformed)
                    
#                     logger.info(f"[FETCH] NewsAPI: Fetched {len(transformed_articles)} articles for {category}")
#                     return transformed_articles
#                 else:
#                     error_text = await response.text()
#                     logger.error(f"NewsAPI error: {response.status} - {error_text}")
#                     return []
                    
#         except Exception as e:
#             logger.error(f"NewsAPI category fetch failed for {category}: {str(e)}")
#             return []
    
#     def _transform_newsapi_article(self, article: Dict[str, Any], category: str) -> Optional[Dict[str, Any]]:
#         """Transform NewsAPI article to our format"""
#         try:
#             # Skip articles without content
#             if not article.get('title') or not article.get('description'):
#                 return None
            
#             return {
#                 'title': article.get('title', '').strip(),
#                 'content': article.get('content', article.get('description', '')),
#                 'source': article.get('source', {}).get('name', 'unknown'),
#                 'url': article.get('url', ''),
#                 'published_at': article.get('publishedAt', ''),
#                 'category': category,
#                 'author': article.get('author', ''),
#                 'image_url': article.get('urlToImage', ''),
#                 'language': 'en'
#             }
#         except Exception as e:
#             logger.warning(f"Article transformation failed: {str(e)}")
#             return None
    
#     async def _close_session(self):
#         """Close aiohttp session"""
#         if self.session and not self.session.closed:
#             await self.session.close()

# class RSSService:
#     """Service for fetching news from RSS feeds with better error handling"""
    
#     def __init__(self):
#         self.rss_feeds = {
#             'technology': [
#                 'https://feeds.arstechnica.com/arstechnica/index',
#                 'https://techcrunch.com/feed/',
#                 'https://rss.nytimes.com/services/xml/rss/nyt/Technology.xml'
#             ],
#             'business': [
#                 'https://feeds.reuters.com/reuters/businessNews',
#                 'https://rss.nytimes.com/services/xml/rss/nyt/Business.xml',
#                 'https://www.bloomberg.com/feeds/podcasts/etf-report.xml'
#             ],
#             'politics': [
#                 'https://feeds.reuters.com/Reuters/PoliticsNews',
#                 'https://rss.nytimes.com/services/xml/rss/nyt/Politics.xml'
#             ]
#         }
    
#     async def fetch_articles(self, categories: List[str], max_articles: int = 10) -> List[Dict[str, Any]]:
#         """Fetch articles from RSS feeds with category filtering"""
#         try:
#             all_articles = []
#             articles_per_category = max(1, max_articles // len(categories)) if categories else max_articles
            
#             for category in categories:
#                 if category in self.rss_feeds:
#                     feeds = self.rss_feeds[category]
#                     for feed_url in feeds:
#                         try:
#                             articles = await self._parse_rss_feed_safe(feed_url, category)
#                             # ✅ FIX: Ensure each article has the correct category
#                             for article in articles:
#                                 article['category'] = category  # Explicitly set category
#                             all_articles.extend(articles)
#                         except Exception as e:
#                             logger.error(f"RSS feed {feed_url} failed: {str(e)}")
#                             continue
            
#             # Limit and return
#             return all_articles[:max_articles]
            
#         except Exception as e:
#             logger.error(f"RSS fetch failed: {str(e)}")
#             return []
    
#     async def _parse_rss_feed_safe(self, feed_url: str, category: str) -> List[Dict[str, Any]]:
#         """Parse RSS feed with comprehensive error handling"""
#         try:
#             import feedparser
#             import warnings
#             import html
            
#             # Suppress all warnings during feed parsing
#             with warnings.catch_warnings():
#                 warnings.simplefilter("ignore")
                
#                 # Parse RSS feed with timeout
#                 feed = feedparser.parse(feed_url)
            
#             # Check if feed parsing was successful
#             if hasattr(feed, 'bozo') and feed.bozo:
#                 logger.warning(f"RSS feed has parsing issues: {feed_url}")
#                 return []
            
#             articles = []
#             for entry in feed.entries[:5]:  # Limit per feed
#                 try:
#                     article = self._transform_rss_entry_safe(entry, category, feed_url)
#                     if article:
#                         articles.append(article)
#                 except Exception as e:
#                     logger.warning(f"Failed to transform RSS entry: {str(e)}")
#                     continue
            
#             logger.info(f"[FETCH] RSS: Fetched {len(articles)} articles from {feed_url}")
#             return articles
            
#         except Exception as e:
#             logger.error(f"RSS parsing failed for {feed_url}: {str(e)}")
#             return []
    
#     def _transform_rss_entry_safe(self, entry: Any, category: str, feed_url: str) -> Optional[Dict[str, Any]]:
#         """Transform RSS entry to our format with comprehensive error handling"""
#         try:
#             # Get title with fallback
#             title = getattr(entry, 'title', 'No Title')
#             if not title or title == 'No Title':
#                 return None
            
#             # Get content - try different possible fields
#             content = ""
#             if hasattr(entry, 'content') and entry.content:
#                 content = entry.content[0].value if hasattr(entry.content[0], 'value') else str(entry.content[0])
#             elif hasattr(entry, 'summary'):
#                 content = entry.summary
#             elif hasattr(entry, 'description'):
#                 content = entry.description
            
#             # Skip if no meaningful content
#             if not content or len(content.strip()) < 50:
#                 return None
            
#             # Clean HTML entities and tags
#             import re
#             content = re.sub('<[^<]+?>', '', content)  # Remove HTML tags
#             content = html.unescape(content)  # Unescape HTML entities
            
#             # Get URL
#             url = getattr(entry, 'link', '')
            
#             # Get published date
#             published_at = ""
#             for date_field in ['published', 'updated', 'created']:
#                 if hasattr(entry, date_field):
#                     published_at = getattr(entry, date_field)
#                     break
            
#             return {
#                 'title': title.strip(),
#                 'content': content.strip(),
#                 'source': self._get_source_from_url(feed_url),
#                 'url': url,
#                 'published_at': published_at,
#                 'category': category,
#                 'author': getattr(entry, 'author', ''),
#                 'language': 'en'
#             }
#         except Exception as e:
#             logger.warning(f"RSS entry transformation failed: {str(e)}")
#             return None
    
#     def _get_source_from_url(self, url: str) -> str:
#         """Extract source name from URL"""
#         try:
#             from urllib.parse import urlparse
#             domain = urlparse(url).netloc
#             # Remove www and extract main domain
#             if domain.startswith('www.'):
#                 domain = domain[4:]
#             return domain.split('.')[0].title()
#         except:
#             return "RSS"



# News API integrations
import logging
import aiohttp
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import json
import html 
import re 

from ..core.config import settings
from ..utils.logger import logger

class NewsAPIService:
    """Service for fetching news from NewsAPI"""
    
    def __init__(self):
        self.base_url = "https://newsapi.org/v2"
        self.api_key = settings.NEWS_API_KEY
        self.session = None
        
        # ✅ FIX: Map your categories to NewsAPI categories + search queries
        self.category_mapping = {
            'technology': {'newsapi_category': 'technology', 'query': 'technology OR tech OR software OR AI'},
            'business': {'newsapi_category': 'business', 'query': 'business OR economy OR markets'},
            'politics': {'newsapi_category': 'general', 'query': 'politics OR government OR election OR policy'},
            'entertainment': {'newsapi_category': 'entertainment', 'query': 'entertainment OR movies OR music'},
            'sports': {'newsapi_category': 'sports', 'query': 'sports OR football OR basketball'},
            'science': {'newsapi_category': 'science', 'query': 'science OR research OR discovery'},
            'health': {'newsapi_category': 'health', 'query': 'health OR medical OR healthcare'}
        }
    
    async def _ensure_session(self):
        """Ensure aiohttp session exists"""
        if self.session is None or self.session.closed:
            timeout = aiohttp.ClientTimeout(total=settings.REQUEST_TIMEOUT)
            self.session = aiohttp.ClientSession(timeout=timeout)
    
    async def fetch_articles(self, categories: List[str], max_articles: int = 20) -> List[Dict[str, Any]]:
        """Fetch articles from NewsAPI with proper category assignment"""
        try:
            await self._ensure_session()
            
            all_articles = []
            articles_per_category = max(1, max_articles // len(categories)) if categories else max_articles
            
            for category in categories:
                try:
                    articles = await self._fetch_category_articles(category, articles_per_category)
                    # ✅ Ensure each article has the correct category
                    for article in articles:
                        article['category'] = category
                    all_articles.extend(articles)
                    
                    # Respect rate limits
                    await asyncio.sleep(0.1)
                    
                except Exception as e:
                    logger.error(f"NewsAPI category {category} failed: {str(e)}")
                    continue
            
            # Limit total articles
            return all_articles[:max_articles]
            
        except Exception as e:
            logger.error(f"NewsAPI fetch failed: {str(e)}")
            return []
        finally:
            await self._close_session()
    
    async def _fetch_category_articles(self, category: str, max_articles: int) -> List[Dict[str, Any]]:
        """Fetch articles for a specific category with query-based filtering"""
        try:
            # Get category mapping
            category_info = self.category_mapping.get(
                category.lower(), 
                {'newsapi_category': 'general', 'query': category}
            )
            
            # Calculate date range (last 24 hours)
            from_date = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
            
            # ✅ FIX: Use 'everything' endpoint with query instead of 'top-headlines'
            # This gives better control over topic filtering
            params = {
                'apiKey': self.api_key,
                'q': category_info['query'],  # Search query for specific topic
                'pageSize': min(max_articles * 2, 50),  # Fetch extra for filtering
                'from': from_date,
                'language': 'en',
                'sortBy': 'publishedAt'
            }
            
            url = f"{self.base_url}/everything"
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    articles = data.get('articles', [])
                    
                    # Transform and filter articles
                    transformed_articles = []
                    for article in articles:
                        transformed = self._transform_newsapi_article(article, category)
                        # ✅ Additional filtering to ensure relevance
                        if transformed and self._is_relevant_to_category(transformed, category):
                            transformed_articles.append(transformed)
                    
                    # Limit to requested amount
                    transformed_articles = transformed_articles[:max_articles]
                    
                    logger.info(f"[FETCH] NewsAPI: Fetched {len(transformed_articles)} articles for {category}")
                    return transformed_articles
                else:
                    error_text = await response.text()
                    logger.error(f"NewsAPI error: {response.status} - {error_text}")
                    return []
                    
        except Exception as e:
            logger.error(f"NewsAPI category fetch failed for {category}: {str(e)}")
            return []
    
    def _is_relevant_to_category(self, article: Dict[str, Any], category: str) -> bool:
        """Check if article is relevant to the requested category"""
        try:
            # Define keywords for each category
            category_keywords = {
                'politics': ['politics', 'government', 'election', 'congress', 'senate', 'president', 
                            'parliament', 'minister', 'policy', 'legislation', 'vote', 'campaign'],
                'technology': ['technology', 'tech', 'software', 'ai', 'artificial intelligence', 
                              'machine learning', 'computer', 'digital', 'startup', 'app', 'data'],
                'business': ['business', 'economy', 'market', 'company', 'financial', 'stock', 
                            'investment', 'revenue', 'profit', 'corporate', 'trade'],
                'science': ['science', 'research', 'study', 'discovery', 'scientist', 'experiment',
                           'laboratory', 'theory', 'biology', 'chemistry', 'physics'],
                'entertainment': ['entertainment', 'movie', 'film', 'music', 'actor', 'celebrity',
                                 'show', 'concert', 'album', 'award', 'streaming'],
                'sports': ['sports', 'football', 'basketball', 'soccer', 'player', 'team', 'game',
                          'match', 'tournament', 'championship', 'league'],
                'health': ['health', 'medical', 'doctor', 'hospital', 'disease', 'treatment',
                          'patient', 'medicine', 'healthcare', 'wellness']
            }
            
            # Get keywords for the category
            keywords = category_keywords.get(category.lower(), [category.lower()])
            
            # Check title and content for keywords
            text_to_check = (article.get('title', '') + ' ' + article.get('content', '')).lower()
            
            # Article is relevant if it contains at least one keyword
            return any(keyword in text_to_check for keyword in keywords)
            
        except Exception as e:
            logger.warning(f"Relevance check failed: {str(e)}")
            return True  # Default to including the article if check fails
    
    def _transform_newsapi_article(self, article: Dict[str, Any], category: str) -> Optional[Dict[str, Any]]:
        """Transform NewsAPI article to our format"""
        try:
            # Skip articles without content
            if not article.get('title') or not article.get('description'):
                return None
            
            return {
                'title': article.get('title', '').strip(),
                'content': article.get('content', article.get('description', '')),
                'source': article.get('source', {}).get('name', 'unknown'),
                'url': article.get('url', ''),
                'published_at': article.get('publishedAt', ''),
                'category': category,
                'author': article.get('author', ''),
                'image_url': article.get('urlToImage', ''),
                'language': 'en'
            }
        except Exception as e:
            logger.warning(f"Article transformation failed: {str(e)}")
            return None
    
    async def _close_session(self):
        """Close aiohttp session"""
        if self.session and not self.session.closed:
            await self.session.close()

class RSSService:
    """Service for fetching news from RSS feeds with better error handling"""
    
    def __init__(self):
        self.rss_feeds = {
            'technology': [
                'https://feeds.arstechnica.com/arstechnica/index',
                'https://techcrunch.com/feed/',
                'https://rss.nytimes.com/services/xml/rss/nyt/Technology.xml'
            ],
            'business': [
                'https://feeds.reuters.com/reuters/businessNews',
                'https://rss.nytimes.com/services/xml/rss/nyt/Business.xml',
                'https://www.bloomberg.com/feeds/podcasts/etf-report.xml'
            ],
            'politics': [
                'https://feeds.reuters.com/Reuters/PoliticsNews',
                'https://rss.nytimes.com/services/xml/rss/nyt/Politics.xml',
                'https://www.politico.com/rss/politics08.xml'
            ],
            'science': [
                'https://www.sciencedaily.com/rss/all.xml',
                'https://rss.nytimes.com/services/xml/rss/nyt/Science.xml'
            ],
            'health': [
                'https://rss.nytimes.com/services/xml/rss/nyt/Health.xml'
            ],
            'entertainment': [
                'https://rss.nytimes.com/services/xml/rss/nyt/Movies.xml'
            ],
            'sports': [
                'https://rss.nytimes.com/services/xml/rss/nyt/Sports.xml'
            ]
        }
    
    async def fetch_articles(self, categories: List[str], max_articles: int = 10) -> List[Dict[str, Any]]:
        """Fetch articles from RSS feeds with category filtering"""
        try:
            all_articles = []
            articles_per_category = max(1, max_articles // len(categories)) if categories else max_articles
            
            for category in categories:
                if category in self.rss_feeds:
                    feeds = self.rss_feeds[category]
                    for feed_url in feeds:
                        try:
                            articles = await self._parse_rss_feed_safe(feed_url, category)
                            # ✅ Ensure each article has the correct category
                            for article in articles:
                                article['category'] = category
                            all_articles.extend(articles)
                        except Exception as e:
                            logger.error(f"RSS feed {feed_url} failed: {str(e)}")
                            continue
                else:
                    logger.warning(f"No RSS feeds configured for category: {category}")
            
            # Limit and return
            return all_articles[:max_articles]
            
        except Exception as e:
            logger.error(f"RSS fetch failed: {str(e)}")
            return []
    
    async def _parse_rss_feed_safe(self, feed_url: str, category: str) -> List[Dict[str, Any]]:
        """Parse RSS feed with comprehensive error handling"""
        try:
            import feedparser
            import warnings
            import html
            
            # Suppress all warnings during feed parsing
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                
                # Parse RSS feed with timeout
                feed = feedparser.parse(feed_url)
            
            # Check if feed parsing was successful
            if hasattr(feed, 'bozo') and feed.bozo:
                logger.warning(f"RSS feed has parsing issues: {feed_url}")
                return []
            
            articles = []
            for entry in feed.entries[:5]:  # Limit per feed
                try:
                    article = self._transform_rss_entry_safe(entry, category, feed_url)
                    if article:
                        articles.append(article)
                except Exception as e:
                    logger.warning(f"Failed to transform RSS entry: {str(e)}")
                    continue
            
            logger.info(f"[FETCH] RSS: Fetched {len(articles)} articles from {feed_url}")
            return articles
            
        except Exception as e:
            logger.error(f"RSS parsing failed for {feed_url}: {str(e)}")
            return []
    
    def _transform_rss_entry_safe(self, entry: Any, category: str, feed_url: str) -> Optional[Dict[str, Any]]:
        """Transform RSS entry to our format with comprehensive error handling"""
        try:
            # Get title with fallback
            title = getattr(entry, 'title', 'No Title')
            if not title or title == 'No Title':
                return None
            
            # Get content - try different possible fields
            content = ""
            if hasattr(entry, 'content') and entry.content:
                content = entry.content[0].value if hasattr(entry.content[0], 'value') else str(entry.content[0])
            elif hasattr(entry, 'summary'):
                content = entry.summary
            elif hasattr(entry, 'description'):
                content = entry.description
            
            # Skip if no meaningful content
            if not content or len(content.strip()) < 50:
                return None
            
            # Clean HTML entities and tags
            import re
            content = re.sub('<[^<]+?>', '', content)  # Remove HTML tags
            content = html.unescape(content)  # Unescape HTML entities
            
            # Get URL
            url = getattr(entry, 'link', '')
            
            # Get published date
            published_at = ""
            for date_field in ['published', 'updated', 'created']:
                if hasattr(entry, date_field):
                    published_at = getattr(entry, date_field)
                    break
            
            return {
                'title': title.strip(),
                'content': content.strip(),
                'source': self._get_source_from_url(feed_url),
                'url': url,
                'published_at': published_at,
                'category': category,
                'author': getattr(entry, 'author', ''),
                'language': 'en'
            }
        except Exception as e:
            logger.warning(f"RSS entry transformation failed: {str(e)}")
            return None
    
    def _get_source_from_url(self, url: str) -> str:
        """Extract source name from URL"""
        try:
            from urllib.parse import urlparse
            domain = urlparse(url).netloc
            # Remove www and extract main domain
            if domain.startswith('www.'):
                domain = domain[4:]
            return domain.split('.')[0].title()
        except:
            return "RSS"