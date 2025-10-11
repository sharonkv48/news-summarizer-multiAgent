# GPT-3.5 Turbo
import logging
import asyncio
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import json

from ..core.clients import azure_clients
from ..core.config import settings
from ..services.cache import cache_manager
from ..services.validation import ValidationService
from ..utils.logger import logger
from ..utils.prompts import SUMMARY_PROMPTS

class SummarizerAgent:
    """Summarizer agent that generates concise summaries using GPT-3.5 Turbo"""
    
    def __init__(self):
        self.validation_service = ValidationService()
        self.model_deployment = settings.AZURE_GPT35_DEPLOYMENT
        self.max_concurrent_requests = 5  # Limit concurrent API calls
        self.summary_strategies = {
            "standard": {
                "max_tokens": 300,
                "temperature": 0.3,
                "prompt_template": "standard"
            },
            "concise": {
                "max_tokens": 150,
                "temperature": 0.2,
                "prompt_template": "concise"
            },
            "detailed": {
                "max_tokens": 500,
                "temperature": 0.4,
                "prompt_template": "detailed"
            },
            "key_points": {
                "max_tokens": 200,
                "temperature": 0.1,
                "prompt_template": "key_points"
            }
        }
    
    async def summarize_articles(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Main method to summarize articles"""
        try:
            logger.info("[SUMMARY] Summarizer: Starting article summarization")
            
            processed_articles = state.get("processed_articles", [])
            summarization_strategy = state.get("summarization_strategy", {})
            
            if not processed_articles:
                logger.warning("[WARNING] No articles to summarize")
                state["summaries"] = []
                return state
            
            # Get strategy configuration
            strategy_name = summarization_strategy.get("strategy", "standard")
            strategy_config = self.summary_strategies.get(strategy_name, self.summary_strategies["standard"])
            
            # Check cache for existing summaries
            cached_summaries = await self._get_cached_summaries(processed_articles)
            articles_to_process = [article for i, article in enumerate(processed_articles) 
                                if i not in cached_summaries]
            
            logger.info(f"[CACHE] Using {len(cached_summaries)} cached summaries, generating {len(articles_to_process)} new ones")
            
            # Generate summaries for uncached articles
            new_summaries = []
            summarization_errors = []
            
            if articles_to_process:
                new_summaries, new_errors = await self._generate_summaries_batch(
                    articles_to_process, 
                    strategy_config
                )
                summarization_errors.extend(new_errors)
                
                # Cache new summaries
                await self._cache_summaries(articles_to_process, new_summaries)
            
            # [OK] FIX: Filter out any None or invalid summaries before combining
            valid_cached = [
                s for s in cached_summaries 
                if s and isinstance(s, dict) and s.get("article_id") and s.get("summary")
            ]
            valid_new = [
                s for s in new_summaries 
                if s and isinstance(s, dict) and s.get("article_id") and s.get("summary")
            ]
            
            all_summaries = valid_cached + valid_new
            
            logger.info(f"[FILTER] Valid summaries: {len(valid_cached)} cached + {len(valid_new)} new = {len(all_summaries)} total")
            
            # Validate summaries
            validation_result = await self.validation_service.validate_summaries(all_summaries)
            
            # Update state
            state["summaries"] = all_summaries
            state["summarization_errors"] = summarization_errors
            state["summarization_metrics"] = {
                "total_articles": len(processed_articles),
                "cached_summaries": len(valid_cached),
                "new_summaries": len(valid_new),
                "failed_summaries": len(summarization_errors),
                "strategy_used": strategy_name,
                "validation_result": validation_result
            }
            
            logger.info(f"[OK] Summarizer: Generated {len(all_summaries)} summaries "
                       f"({len(valid_cached)} cached, {len(valid_new)} new)")
            
            return state
            
        except Exception as e:
            logger.error(f"[ERROR] Summarizer: Summarization failed: {str(e)}")
            state.setdefault("summarization_errors", []).append(f"Summarization failed: {str(e)}")
            state["summaries"] = []
            return state
    
    async def _generate_summaries_batch(self, articles: List[Dict], strategy_config: Dict) -> Tuple[List[Dict], List[str]]:
        """Generate summaries for a batch of articles with rate limiting"""
        summaries = []
        errors = []
        
        # Process in batches to respect rate limits
        batch_size = self.max_concurrent_requests
        for i in range(0, len(articles), batch_size):
            batch = articles[i:i + batch_size]
            
            # Create tasks for concurrent processing
            tasks = []
            for article in batch:
                task = self._generate_single_summary(article, strategy_config)
                tasks.append(task)
            
            # Process batch concurrently
            try:
                batch_results = await asyncio.gather(*tasks, return_exceptions=True)
                
                for j, result in enumerate(batch_results):
                    article_index = i + j
                    article = batch[j]
                    article_id = article.get("id", f"article_{article_index}")
                    
                    if isinstance(result, Exception):
                        error_msg = f"Article {article_id}: {str(result)}"
                        errors.append(error_msg)
                        logger.warning(f"Summary generation failed for article {article_id}: {str(result)}")
                    # [OK] FIX: Validate result is a proper dict with required fields
                    elif result and isinstance(result, dict) and result.get("article_id") and result.get("summary"):
                        summaries.append(result)
                    else:
                        error_msg = f"Article {article_id}: Invalid or empty summary object"
                        errors.append(error_msg)
                        logger.warning(f"[SKIP] {error_msg}")
                        
            except Exception as e:
                logger.error(f"Batch processing failed: {str(e)}")
                for j in range(len(batch)):
                    article_id = batch[j].get("id", f"article_{i+j}")
                    errors.append(f"Article {article_id}: Batch processing error")
            
            # Rate limiting between batches
            if i + batch_size < len(articles):
                await asyncio.sleep(0.5)  # Small delay between batches
        
        logger.info(f"[BATCH] Generated {len(summaries)} summaries, {len(errors)} errors")
        return summaries, errors

    async def _generate_single_summary(self, article: Dict, strategy_config: Dict) -> Optional[Dict]:
        """Generate summary for a single article - PASS URL THROUGH"""
        try:
            # [OK] Get URL from article
            source_url = article.get("url", "")
            article_id = article.get("id", "")
            title = article.get("title", "")
            content = article.get("content", "")
            
            if not content or len(content.strip()) < 30:  # Reduced threshold
                logger.warning(f"Article {article_id}: Content too short but attempting summary")
                # Still try to create a basic summary
            
            # Prepare prompt based on strategy
            prompt_template = strategy_config.get("prompt_template", "standard")
            system_prompt, user_prompt = self._prepare_summary_prompt(
                title, content, prompt_template
            )
            
            # Try to generate summary with Azure OpenAI
            summary_text = None
            try:
                summary_text = await azure_clients.create_chat_completion(
                    client_type="gpt35",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    model_deployment=self.model_deployment,
                    max_tokens=strategy_config.get("max_tokens", 300),
                    temperature=strategy_config.get("temperature", 0.3),
                    top_p=0.9
                )
            except Exception as azure_error:
                logger.error(f"[AZURE-ERROR] Article {article_id}: {str(azure_error)}")
                summary_text = self._create_fallback_summary(content)
            
            # [OK] Validate response and use fallback if invalid
            if not summary_text or not isinstance(summary_text, str):
                logger.warning(f"[FALLBACK] Article {article_id}: Invalid response type {type(summary_text)}")
                summary_text = self._create_fallback_summary(content)
            
            if len(summary_text.strip()) < 10:
                logger.warning(f"[FALLBACK] Article {article_id}: Summary too short ({len(summary_text)} chars)")
                summary_text = self._create_fallback_summary(content)
            
            # [OK] Create summary object WITH URL
            summary = {
                "article_id": article_id,
                "article_title": title,
                "summary": summary_text.strip() if summary_text else f"Summary: {content[:200]}...",
                "summary_length": len(summary_text) if summary_text else len(content),
                "strategy_used": strategy_config.get("prompt_template", "standard"),
                "model_used": self.model_deployment,
                "generated_at": datetime.now().isoformat(),
                "source_url": source_url,  # [OK] CRITICAL: PASS URL THROUGH
                "original_source": article.get("source", "Unknown"),
                "content_analysis": {
                    "original_length": len(content),
                    "compression_ratio": len(summary_text) / len(content) if content and summary_text else 0
                }
            }
            
            logger.info(f"[OK] Generated summary with URL: {source_url[:50]}...")
            return summary
            
        except Exception as e:
            logger.error(f"Single summary generation failed: {str(e)}")
            # Even on failure, return basic summary with URL
            return {
                "article_id": article.get("id", "unknown"),
                "article_title": article.get("title", "Unknown Title"),
                "summary": f"Summary unavailable. Original: {article.get('content', '')[:100]}...",
                "source_url": article.get("url", ""),
                "original_source": article.get("source", "Unknown"),
                "generated_at": datetime.now().isoformat(),
                "fallback": True
            }
    
    def _create_fallback_summary(self, content: str) -> str:
        """Create a simple fallback summary when AI fails"""
        if not content:
            return "Content not available for summary."
        
        # Take first 2-3 sentences
        sentences = content.split('.')
        if len(sentences) > 1:
            summary = sentences[0].strip() + '.'
            if len(sentences) > 1 and len(summary) < 100:
                summary += ' ' + sentences[1].strip() + '.'
        else:
            summary = content[:200].strip()
        
        if len(content) > len(summary):
            summary += "..."
        
        return summary
    
    def _create_emergency_summary(self, article: Dict) -> Dict:
        """Create an emergency summary when everything fails - ALWAYS returns valid Dict WITH SOURCE URL"""
        title = article.get("title", "Untitled Article")
        content = article.get("content", "")
        article_id = article.get("id", f"emergency_{int(datetime.now().timestamp())}")
        source_url = article.get("url", "")  # [OK] GET SOURCE URL
        
        # Create a basic summary from available content
        if content and len(content) > 50:
            fallback_text = self._create_fallback_summary(content)
        else:
            fallback_text = f"Summary for '{title}'. Full content not available."
        
        # Ensure minimum length
        if len(fallback_text) < 20:
            fallback_text = f"Article: {title}. Content details are limited."
        
        return {
            "article_id": article_id,
            "article_title": title,
            "summary": fallback_text,
            "summary_length": len(fallback_text),
            "strategy_used": "emergency_fallback",
            "model_used": "fallback",
            "generated_at": datetime.now().isoformat(),
            "source_url": source_url,  # [OK] INCLUDE SOURCE URL
            "original_source": article.get("source", "Unknown"),
            "content_analysis": {
                "original_length": len(content),
                "compression_ratio": 0.3
            }
        }
    
    def _prepare_summary_prompt(self, title: str, content: str, template: str) -> Tuple[str, str]:
        """Prepare system and user prompts for summarization"""
        
        # Truncate content if too long (to manage token usage)
        max_content_length = 4000  # chars
        if len(content) > max_content_length:
            content = content[:max_content_length] + "... [content truncated]"
        
        if template == "concise":
            system_prompt = SUMMARY_PROMPTS["concise_system"]
            user_prompt = SUMMARY_PROMPTS["concise_user"].format(
                title=title, content=content
            )
        elif template == "detailed":
            system_prompt = SUMMARY_PROMPTS["detailed_system"]
            user_prompt = SUMMARY_PROMPTS["detailed_user"].format(
                title=title, content=content
            )
        elif template == "key_points":
            system_prompt = SUMMARY_PROMPTS["key_points_system"]
            user_prompt = SUMMARY_PROMPTS["key_points_user"].format(
                title=title, content=content
            )
        else:  # standard
            system_prompt = SUMMARY_PROMPTS["standard_system"]
            user_prompt = SUMMARY_PROMPTS["standard_user"].format(
                title=title, content=content
            )
        
        return system_prompt, user_prompt
    
    async def _get_cached_summaries(self, articles: List[Dict]) -> List[Dict]:
        """Get cached summaries for articles"""
        try:
            cached_summaries = []
            
            for article in articles:
                article_id = article.get("id")
                if article_id:
                    cache_key = f"summary_{article_id}"
                    cached_summary = await cache_manager.get("summaries", cache_key)
                    if cached_summary:
                        # Validate cache is still relevant (same content hash)
                        current_content_hash = self._generate_content_hash(article.get("content", ""))
                        cached_content_hash = cached_summary.get("content_hash")
                        
                        if cached_content_hash == current_content_hash:
                            cached_summaries.append(cached_summary)
                        else:
                            # Content changed, invalidate cache
                            await cache_manager.delete("summaries", cache_key)
            
            return cached_summaries
            
        except Exception as e:
            logger.warning(f"Cache retrieval failed: {str(e)}")
            return []
    
    async def _cache_summaries(self, articles: List[Dict], summaries: List[Dict]):
        """Cache generated summaries"""
        try:
            # Create mapping for easy lookup
            summary_map = {summary["article_id"]: summary for summary in summaries}
            
            for article in articles:
                article_id = article.get("id")
                if article_id and article_id in summary_map:
                    summary = summary_map[article_id]
                    # Add content hash for cache validation
                    summary["content_hash"] = self._generate_content_hash(article.get("content", ""))
                    
                    cache_key = f"summary_{article_id}"
                    await cache_manager.set("summaries", cache_key, summary, ttl_hours=24)  # 24 hours
            
            logger.info(f"[CACHE] Cached {len(summaries)} summaries")
            
        except Exception as e:
            logger.warning(f"Cache storage failed: {str(e)}")
    
    def _generate_content_hash(self, content: str) -> str:
        """Generate hash for content to detect changes"""
        import hashlib
        return hashlib.md5(content.encode()).hexdigest()
    
    async def generate_alternative_summary(self, article: Dict, style: str = "standard") -> Optional[str]:
        """Generate alternative summary style for an article (for comparison)"""
        try:
            if style not in self.summary_strategies:
                style = "standard"
            
            strategy_config = self.summary_strategies[style]
            system_prompt, user_prompt = self._prepare_summary_prompt(
                article.get("title", ""),
                article.get("content", ""),
                style
            )
            
            summary_text = await azure_clients.create_chat_completion(
                client_type="gpt35",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                model_deployment=self.model_deployment,
                max_tokens=strategy_config.get("max_tokens", 300),
                temperature=strategy_config.get("temperature", 0.3)
            )
            
            return summary_text.strip() if summary_text else None
            
        except Exception as e:
            logger.error(f"Alternative summary generation failed: {str(e)}")
            return None

# Global summarizer instance
summarizer = SummarizerAgent()