# GPT-4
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
from ..utils.prompts import BIAS_ANALYSIS_PROMPTS

class BiasAnalystAgent:
    """Bias analyst agent that analyzes articles for political leaning, sentiment, and bias using GPT-4"""
    
    def __init__(self):
        self.validation_service = ValidationService()
        self.model_deployment = settings.AZURE_GPT4_DEPLOYMENT
        self.max_concurrent_requests = 3  # Lower due to GPT-4 cost/limits
        self.analysis_categories = {
            "political_leaning": ["left", "center", "right", "unknown", "mixed"],
            "sentiment": ["positive", "negative", "neutral", "mixed"],
            "factuality": ["high", "medium", "low", "unknown"],
            "bias_confidence": ["high", "medium", "low"]
        }
    
    async def analyze_bias(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Main method to analyze bias in articles and summaries"""
        try:
            logger.info("[BIAS] Bias Analyst: Starting bias analysis")
            
            summaries = state.get("summaries", [])
            bias_priority = state.get("bias_analysis_priority", {})
            
            # [OK] FIX: Filter invalid summaries
            valid_summaries = [s for s in summaries if s is not None and isinstance(s, dict)]
            
            if not valid_summaries:
                logger.warning("[WARNING] No valid summaries available for bias analysis")
                state["bias_analyses"] = []
                return state
            
            # [OK] FIX: Always analyze at least some articles, even with small input
            min_articles_to_analyze = min(2, len(valid_summaries))  # At least 2 or all if less
            
            # Prioritize articles for analysis
            articles_to_analyze = self._prioritize_articles_for_analysis(valid_summaries, bias_priority)
            
            # [OK] FIX: Ensure we analyze at least minimum number of articles
            if len(articles_to_analyze) < min_articles_to_analyze:
                # Add more articles to reach minimum
                additional_needed = min_articles_to_analyze - len(articles_to_analyze)
                analyzed_ids = {a["article_id"] for a in articles_to_analyze}
                
                for summary in valid_summaries:
                    if summary["article_id"] not in analyzed_ids and additional_needed > 0:
                        article = summary.copy()
                        article["analysis_priority"] = "medium"  # Default priority
                        articles_to_analyze.append(article)
                        additional_needed -= 1
                
                logger.info(f"[METRICS] Added {min_articles_to_analyze - len(articles_to_analyze)} additional articles for analysis")
            
            if not articles_to_analyze:
                logger.info("[METRICS] No articles selected for bias analysis")
                state["bias_analyses"] = []
                return state
            
            # Check cache for existing analyses
            cached_analyses = await self._get_cached_analyses(articles_to_analyze)
            articles_to_process = [article for i, article in enumerate(articles_to_analyze) 
                                 if i not in cached_analyses]
            
            logger.info(f"[CACHE] Using {len(cached_analyses)} cached analyses, generating {len(articles_to_process)} new ones")
            
            # Generate analyses for uncached articles
            new_analyses = []
            analysis_errors = []
            
            if articles_to_process:
                new_analyses, new_errors = await self._generate_analyses_batch(
                    articles_to_process
                )
                analysis_errors.extend(new_errors)
                
                # Cache new analyses
                await self._cache_analyses(articles_to_process, new_analyses)
            
            # Combine cached and new analyses
            all_analyses = cached_analyses + new_analyses
            
            # Validate analyses
            validation_result = await self.validation_service.validate_bias_analyses(all_analyses)
            
            # Update state
            state["bias_analyses"] = all_analyses
            state["bias_analysis_errors"] = analysis_errors
            state["bias_analysis_metrics"] = {
                "total_prioritized": len(articles_to_analyze),
                "cached_analyses": len(cached_analyses),
                "new_analyses": len(new_analyses),
                "failed_analyses": len(analysis_errors),
                "high_priority_analyzed": len([a for a in all_analyses if a.get("priority") == "high"]),
                "validation_result": validation_result
            }
            
            logger.info(f"[OK] Bias Analyst: Generated {len(all_analyses)} analyses "
                       f"({len(cached_analyses)} cached, {len(new_analyses)} new)")
            
            return state
            
        except Exception as e:
            logger.error(f"[ERROR] Bias Analyst: Bias analysis failed: {str(e)}")
            state.setdefault("bias_analysis_errors", []).append(f"Bias analysis failed: {str(e)}")
            state["bias_analyses"] = []
            return state
    
    def _prioritize_articles_for_analysis(self, summaries: List[Dict], bias_priority: Dict) -> List[Dict]:
        """Select which articles to analyze - be more inclusive"""
        try:
            # [OK] FIX: Filter out invalid summaries first
            valid_summaries = [s for s in summaries if s is not None and isinstance(s, dict)]
            
            if not valid_summaries:
                logger.warning("No valid summaries available for bias analysis")
                return []
            
            # [OK] FIX: If we have orchestrator priority, use it
            if bias_priority and "high_priority" in bias_priority:
                high_priority_indices = bias_priority.get("high_priority", [])
                medium_priority_indices = bias_priority.get("medium_priority", [])
                
                prioritized_articles = []
                
                # Add high priority articles
                for idx in high_priority_indices:
                    if idx < len(valid_summaries):
                        article = valid_summaries[idx].copy()
                        article["analysis_priority"] = "high"
                        prioritized_articles.append(article)
                
                # [OK] FIX: Be more generous with medium priority
                medium_limit = max(3, len(high_priority_indices))  # At least 3 medium priority
                for idx in medium_priority_indices[:medium_limit]:
                    if idx < len(valid_summaries):
                        article = valid_summaries[idx].copy()
                        article["analysis_priority"] = "medium"
                        prioritized_articles.append(article)
                
                logger.info(f"[METRICS] Using orchestrator priority: {len(prioritized_articles)} articles")
                return prioritized_articles
            
            else:
                # [OK] FIX: Fallback - analyze more articles when no priority is given
                return self._fallback_prioritization_generous(valid_summaries)
                
        except Exception as e:
            logger.error(f"Priority analysis failed: {str(e)}")
            # [OK] FIX: In case of error, analyze first few articles
            return [s.copy() for s in valid_summaries[:3]]
    
    def _fallback_prioritization_generous(self, summaries: List[Dict]) -> List[Dict]:
        """More generous fallback prioritization"""
        try:
            prioritized = []
            controversial_keywords = [
                "political", "government", "election", "policy", "controversial", 
                "debate", "protest", "law", "bill", "regulation", "administration",
                "trump", "biden", "republican", "democrat", "congress", "senate"
            ]
            
            # First pass: look for obviously controversial articles
            high_priority_count = 0
            for summary in summaries:
                content = f"{summary.get('article_title', '')} {summary.get('summary', '')}".lower()
                
                # Score based on controversial keywords
                keyword_count = sum(1 for keyword in controversial_keywords if keyword in content)
                
                if keyword_count >= 2:
                    article = summary.copy()
                    article["analysis_priority"] = "high"
                    prioritized.append(article)
                    high_priority_count += 1
            
            # [OK] FIX: If we found high-priority articles, add some medium ones too
            if high_priority_count > 0:
                medium_added = 0
                for summary in summaries:
                    if summary not in [p["article"] for p in prioritized]:  # Not already added
                        content = f"{summary.get('article_title', '')} {summary.get('summary', '')}".lower()
                        keyword_count = sum(1 for keyword in controversial_keywords if keyword in content)
                        
                        if keyword_count >= 1 and medium_added < 3:  # Add up to 3 medium priority
                            article = summary.copy()
                            article["analysis_priority"] = "medium"
                            prioritized.append(article)
                            medium_added += 1
            
            # [OK] FIX: If no controversial articles found, analyze a mix
            if not prioritized:
                # Take a sample of articles for analysis
                sample_size = min(5, len(summaries))
                for i, summary in enumerate(summaries[:sample_size]):
                    article = summary.copy()
                    # Mark first 2 as high, rest as medium
                    article["analysis_priority"] = "high" if i < 2 else "medium"
                    prioritized.append(article)
                
                logger.info(f"[METRICS] No controversial articles found, analyzing {len(prioritized)} sample articles")
            else:
                logger.info(f"[METRICS] Found {len(prioritized)} articles for bias analysis ({high_priority_count} high priority)")
            
            return prioritized
                
        except Exception as e:
            logger.warning(f"Fallback prioritization failed: {str(e)}")
            # Ultimate fallback: analyze first 3 articles
            return [s.copy() for s in summaries[:3]]
    
    async def _generate_analyses_batch(self, articles: List[Dict]) -> Tuple[List[Dict], List[str]]:
        """Generate bias analyses for a batch of articles"""
        analyses = []
        errors = []
        
        # Process in smaller batches due to GPT-4 constraints
        batch_size = self.max_concurrent_requests
        for i in range(0, len(articles), batch_size):
            batch = articles[i:i + batch_size]
            
            # Create tasks for concurrent processing
            tasks = []
            for article in batch:
                task = self._generate_single_analysis(article)
                tasks.append(task)
            
            # Process batch concurrently
            try:
                batch_results = await asyncio.gather(*tasks, return_exceptions=True)
                
                for j, result in enumerate(batch_results):
                    article_index = i + j
                    if isinstance(result, Exception):
                        error_msg = f"Article {article_index}: {str(result)}"
                        errors.append(error_msg)
                        logger.warning(f"Bias analysis failed for article {article_index}: {str(result)}")
                    elif result:
                        analyses.append(result)
                    else:
                        errors.append(f"Article {article_index}: No analysis generated")
                        
            except Exception as e:
                logger.error(f"Batch processing failed: {str(e)}")
                for j in range(len(batch)):
                    errors.append(f"Article {i + j}: Batch processing error")
            
            # Rate limiting between batches (GPT-4 is more expensive)
            if i + batch_size < len(articles):
                await asyncio.sleep(1.0)  # Longer delay for GPT-4
        
        return analyses, errors
    
    async def _generate_single_analysis(self, article: Dict) -> Optional[Dict]:
        """Generate bias analysis for a single article"""
        try:
            article_id = article.get("article_id", "")
            title = article.get("article_title", "")
            summary = article.get("summary", "")
            priority = article.get("analysis_priority", "medium")
            
            if not summary or len(summary.strip()) < 20:
                logger.warning(f"Article {article_id}: Summary too short for bias analysis")
                return None
            
            # Prepare analysis prompt
            system_prompt = BIAS_ANALYSIS_PROMPTS["system"]
            user_prompt = BIAS_ANALYSIS_PROMPTS["user"].format(
                title=title, content=summary
            )
            
            # Generate analysis using Azure OpenAI GPT-4
            analysis_text = await azure_clients.create_chat_completion(
                client_type="gpt4",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                model_deployment=self.model_deployment,
                max_tokens=800,  # More tokens for detailed analysis
                temperature=0.1,  # Lower temperature for more consistent analysis
                top_p=0.9
            )
            
            if not analysis_text or len(analysis_text.strip()) < 10:
                logger.warning(f"Article {article_id}: Generated analysis is too short")
                return None
            
            # Parse the analysis into structured data
            structured_analysis = self._parse_analysis_response(analysis_text, article_id)
            
            # Create analysis object
            analysis = {
                "article_id": article_id,
                "article_title": title,
                "analysis_text": analysis_text.strip(),
                "priority": priority,
                "model_used": self.model_deployment,
                "analyzed_at": datetime.now().isoformat(),
                **structured_analysis
            }
            
            return analysis
            
        except Exception as e:
            logger.error(f"Single analysis generation failed for article {article.get('article_id', 'unknown')}: {str(e)}")
            raise
    
    def _parse_analysis_response(self, analysis_text: str, article_id: str) -> Dict[str, Any]:
        """Parse AI response with better consistency and fallbacks"""
        try:
            # Initialize with sensible defaults
            structured_analysis = {
                "political_leaning": "center",  # Default to center instead of unknown
                "sentiment": "neutral",
                "factuality_score": 0.7,
                "bias_confidence": "medium",
                "bias_indicators": [],
                "key_findings": [],
                "analysis_quality": "medium"
            }
            
            analysis_lower = analysis_text.lower()
            
            # Enhanced political leaning detection
            leaning_indicators = {
                "left": [
                    "progressive", "liberal", "left-leaning", "democrat", "progressive", 
                    "social justice", "equality", "government intervention", "universal"
                ],
                "right": [
                    "conservative", "right-leaning", "republican", "conservative",
                    "free market", "limited government", "traditional", "fiscal"
                ],
                "center": [
                    "centrist", "moderate", "balanced", "neutral", "center",
                    "bipartisan", "middle ground", "objective"
                ]
            }
            
            # Count matches for each leaning
            leaning_scores = {}
            for leaning, indicators in leaning_indicators.items():
                score = sum(2 if f" {indicator} " in f" {analysis_lower} " else 0 for indicator in indicators)
                leaning_scores[leaning] = score
            
            # Determine leaning with confidence
            max_score = max(leaning_scores.values())
            if max_score >= 2:  # Strong signal
                structured_analysis["political_leaning"] = max(leaning_scores.items(), key=lambda x: x[1])[0]
                structured_analysis["bias_confidence"] = "high"
            elif max_score >= 1:  # Weak signal
                structured_analysis["political_leaning"] = max(leaning_scores.items(), key=lambda x: x[1])[0]
                structured_analysis["bias_confidence"] = "low"
            else:
                # No clear signal, use content-based fallback
                structured_analysis["political_leaning"] = self._fallback_leaning_detection(analysis_lower)
                structured_analysis["bias_confidence"] = "low"
            
            # Enhanced sentiment detection
            sentiment_words = {
                "positive": ["positive", "favorable", "supportive", "optimistic", "praising", "success", "achievement"],
                "negative": ["negative", "critical", "unfavorable", "pessimistic", "condemning", "problem", "issue"],
                "mixed": ["mixed", "balanced", "both positive and negative", "complex", "nuanced"]
            }
            
            for sentiment, words in sentiment_words.items():
                if any(word in analysis_lower for word in words):
                    structured_analysis["sentiment"] = sentiment
                    break
            
            # Improved factuality scoring
            factuality_indicators = {
                "high": ["well-sourced", "evidence-based", "verified", "factual", "accurate", "supported"],
                "low": ["unsubstantiated", "speculative", "rumor", "unverified", "claim without evidence"]
            }
            
            factuality_score = 0.7  # Default
            for level, indicators in factuality_indicators.items():
                for indicator in indicators:
                    if indicator in analysis_lower:
                        if level == "high":
                            factuality_score = min(0.9, factuality_score + 0.1)
                        else:
                            factuality_score = max(0.3, factuality_score - 0.2)
            
            structured_analysis["factuality_score"] = round(factuality_score, 2)
            
            return structured_analysis
            
        except Exception as e:
            logger.warning(f"Analysis parsing failed for article {article_id}: {str(e)}")
            # Return conservative defaults
            return {
                "political_leaning": "center",
                "sentiment": "neutral", 
                "factuality_score": 0.5,
                "bias_confidence": "low",
                "bias_indicators": [],
                "analysis_quality": "low"
            }

    def _fallback_leaning_detection(self, content: str) -> str:
        """Fallback leaning detection based on content patterns"""
        # Tech/business content often leans center
        tech_business_terms = ["startup", "valuation", "funding", "tech", "ai", "software", "business"]
        if any(term in content for term in tech_business_terms):
            return "center"
        
        # Political content might need more nuance, but default to center
        political_terms = ["government", "policy", "election", "congress"]
        if any(term in content for term in political_terms):
            return "center"  # Conservative default
        
        return "center"  # Ultimate fallback
    
    async def _get_cached_analyses(self, articles: List[Dict]) -> List[Dict]:
        """Get cached bias analyses for articles"""
        try:
            cached_analyses = []
            
            for article in articles:
                article_id = article.get("article_id")
                if article_id:
                    cache_key = f"bias_analysis_{article_id}"
                    cached_analysis = await cache_manager.get("bias_analyses", cache_key)
                    if cached_analysis:
                        # Validate cache is still relevant
                        current_content_hash = self._generate_analysis_hash(
                            article.get("article_title", ""), 
                            article.get("summary", "")
                        )
                        cached_content_hash = cached_analysis.get("content_hash")
                        
                        if cached_content_hash == current_content_hash:
                            cached_analyses.append(cached_analysis)
                        else:
                            # Content changed, invalidate cache
                            await cache_manager.delete("bias_analyses", cache_key)
            
            return cached_analyses
            
        except Exception as e:
            logger.warning(f"Bias analysis cache retrieval failed: {str(e)}")
            return []
    
    async def _cache_analyses(self, articles: List[Dict], analyses: List[Dict]):
        """Cache generated bias analyses"""
        try:
            # Create mapping for easy lookup
            analysis_map = {analysis["article_id"]: analysis for analysis in analyses}
            
            for article in articles:
                article_id = article.get("article_id")
                if article_id and article_id in analysis_map:
                    analysis = analysis_map[article_id]
                    # Add content hash for cache validation
                    analysis["content_hash"] = self._generate_analysis_hash(
                        article.get("article_title", ""),
                        article.get("summary", "")
                    )
                    
                    cache_key = f"bias_analysis_{article_id}"
                    await cache_manager.set("bias_analyses", cache_key, analysis, ttl_hours=48)  # 48 hours
            
            logger.info(f"[CACHE] Cached {len(analyses)} bias analyses")
            
        except Exception as e:
            logger.warning(f"Bias analysis cache storage failed: {str(e)}")
    
    def _generate_analysis_hash(self, title: str, summary: str) -> str:
        """Generate hash for analysis content to detect changes"""
        import hashlib
        content = f"{title}{summary}"
        return hashlib.md5(content.encode()).hexdigest()
    
    async def analyze_article_comprehensive(self, article: Dict) -> Optional[Dict]:
        """Comprehensive bias analysis for a single article (for detailed review)"""
        try:
            # More detailed prompt for comprehensive analysis
            system_prompt = """You are an expert media analyst. Provide a comprehensive bias analysis including:
1. Political leaning with confidence level
2. Emotional sentiment and tone
3. Factuality assessment with specific evidence
4. Specific bias indicators found
5. Framing techniques used
6. Omissions or selective reporting
7. Overall assessment of objectivity

Provide specific examples from the text to support your analysis."""
            
            user_prompt = f"""Provide a comprehensive bias analysis of this news article:

TITLE: {article.get('title', '')}
CONTENT: {article.get('content', '')}

Analyze for political bias, sentiment, factuality, and objectivity. Provide specific evidence from the text."""
            
            analysis_text = await azure_clients.create_chat_completion(
                client_type="gpt4",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                model_deployment=self.model_deployment,
                max_tokens=1200,
                temperature=0.1
            )
            
            if analysis_text:
                return {
                    "article_id": article.get("id", ""),
                    "comprehensive_analysis": analysis_text.strip(),
                    "generated_at": datetime.now().isoformat()
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Comprehensive analysis failed: {str(e)}")
            return None

# Global bias analyst instance
bias_analyst = BiasAnalystAgent()