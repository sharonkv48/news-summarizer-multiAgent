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
from ..utils.prompts import NEWSLETTER_PROMPTS

class NewsletterComposerAgent:
    """Newsletter composer agent that synthesizes articles and analyses into a balanced newsletter"""
    
    def __init__(self):
        self.validation_service = ValidationService()
        self.model_deployment = settings.AZURE_GPT4_DEPLOYMENT
        self.newsletter_templates = {
            "balanced": {
                "name": "Balanced Digest",
                "description": "Even-handed coverage with multiple perspectives",
                "sections": ["header", "top_stories", "quick_briefs", "analysis_insights"]
            },
            "comprehensive": {
                "name": "Comprehensive Report", 
                "description": "Detailed analysis with in-depth coverage",
                "sections": ["header", "lead_story", "featured_analysis", "sector_updates", "key_takeaways"]
            },
            "executive": {
                "name": "Executive Brief",
                "description": "Concise, high-level summary for busy readers",
                "sections": ["header", "key_developments", "implications", "actionable_insights"]
            },
            "pro_con": {
                "name": "Pro/Con Analysis",
                "description": "Structured comparison of different viewpoints",
                "sections": ["header", "controversial_topics", "perspective_comparison", "balanced_summary"]
            }
        }
    
    async def create_newsletter(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Main method to create the final newsletter"""
        try:
            logger.info("[NEWSLETTER] Newsletter Composer: Creating newsletter")
            
            summaries = state.get("summaries", [])
            bias_analyses = state.get("bias_analyses", [])
            user_preferences = state.get("user_preferences", {})
            
            if not summaries:
                logger.warning("[WARNING] No summaries available for newsletter creation")
                state["newsletter_content"] = self._create_empty_newsletter()
                return state
            
            # Determine newsletter template and structure
            template_name = user_preferences.get("newsletter_template", "balanced")
            template = self.newsletter_templates.get(template_name, self.newsletter_templates["balanced"])
            
            # Cluster articles by topic and perspective
            clusters = await self._cluster_articles(summaries, bias_analyses)
            
            # Generate newsletter sections
            newsletter_sections = await self._generate_newsletter_sections(clusters, template, user_preferences)
            
            # Create final newsletter structure
            newsletter_content = {
                "template": template_name,
                "title": await self._generate_newsletter_title(clusters, template),
                "generated_at": datetime.now().isoformat(),
                "sections": newsletter_sections,
                "metadata": {
                    "total_articles": len(summaries),
                    "articles_analyzed": len(bias_analyses),
                    "clusters_created": len(clusters),
                    "perspective_balance": self._calculate_perspective_balance(clusters),
                    "reading_time": self._estimate_reading_time(newsletter_sections)
                }
            }
            
            # Validate newsletter quality
            validation_result = await self._validate_newsletter(newsletter_content)
            
            # Update state
            state["newsletter_content"] = newsletter_content
            state["clusters"] = clusters
            state["newsletter_metrics"] = {
                "template_used": template_name,
                "validation_result": validation_result,
                "sections_generated": len(newsletter_sections),
                "total_clusters": len(clusters)
            }
            
            logger.info(f"[OK] Newsletter Composer: Created newsletter with {len(newsletter_sections)} sections")
            return state
            
        except Exception as e:
            logger.error(f"[ERROR] Newsletter Composer: Newsletter creation failed: {str(e)}")
            state.setdefault("synthesis_errors", []).append(f"Newsletter creation failed: {str(e)}")
            state["newsletter_content"] = self._create_fallback_newsletter(state)
            return state
    
    async def _cluster_articles(self, summaries: List[Dict], bias_analyses: List[Dict]) -> List[Dict]:
        """Cluster articles by topic and perspective for balanced coverage"""
        try:
            # Create mapping for easy lookup
            analysis_map = {
                analysis["article_id"]: analysis 
                for analysis in bias_analyses 
                if analysis and isinstance(analysis, dict) and analysis.get("article_id")
            }
            
            # ✅ FIX: Comprehensive validation - filter out None/invalid summaries
            valid_summaries = []
            for idx, s in enumerate(summaries):
                if not s or not isinstance(s, dict):
                    logger.warning(f"[SKIP] Summary {idx}: Not a dict (type={type(s)})")
                    continue
                    
                article_id = s.get("article_id")
                title = s.get("article_title")
                summary = s.get("summary")
                
                if not article_id:
                    logger.warning(f"[SKIP] Summary {idx}: Missing article_id")
                    continue
                if not title:
                    logger.warning(f"[SKIP] Summary {idx} ({article_id}): Missing article_title")
                    continue
                if not summary or len(str(summary).strip()) < 10:
                    logger.warning(f"[SKIP] Summary {idx} ({article_id}): Missing or too short summary")
                    continue
                    
                valid_summaries.append(s)
            
            if not valid_summaries:
                logger.warning("[WARNING] No valid summaries for clustering")
                return []
            
            logger.info(f"[CLUSTER] Processing {len(valid_summaries)} valid summaries out of {len(summaries)} total")
            
            # Simple clustering by topic keywords
            clusters = []
            used_articles = set()
            
            # Define topic clusters with keywords
            topic_clusters = {
                "politics_government": ["election", "government", "policy", "law", "congress", "senate", "white house", "political"],
                "technology_innovation": ["tech", "ai", "software", "digital", "innovation", "startup", "technology", "computer", "internet"],
                "business_economy": ["business", "economy", "market", "company", "financial", "economic", "trade", "stock"],
                "health_science": ["health", "medical", "science", "research", "study", "healthcare", "medicine", "clinical"],
                "social_issues": ["social", "community", "rights", "justice", "equality", "diversity", "inclusion", "culture"]
            }
            
            # Cluster articles by topic
            for topic_name, keywords in topic_clusters.items():
                cluster_articles = []
                
                for summary in valid_summaries:
                    if summary["article_id"] in used_articles:
                        continue
                    
                    # Combine title and summary for keyword matching
                    content = f"{summary['article_title']} {summary['summary']}".lower()
                    
                    # Check if article matches topic keywords
                    keyword_matches = sum(1 for keyword in keywords if keyword in content)
                    
                    if keyword_matches >= 1:  # At least 1 keyword match
                        article_data = {
                            "article": summary,
                            "bias_analysis": analysis_map.get(summary["article_id"]),
                            "topic_relevance": keyword_matches / len(keywords)
                        }
                        cluster_articles.append(article_data)
                        used_articles.add(summary["article_id"])
                
                if cluster_articles:
                    clusters.append({
                        "topic": topic_name,
                        "articles": cluster_articles,
                        "perspective_balance": self._analyze_cluster_perspective(cluster_articles),
                        "priority": len(cluster_articles)
                    })
            
            # Add remaining articles to "general" cluster
            general_articles = []
            for summary in valid_summaries:
                if summary["article_id"] not in used_articles:
                    article_data = {
                        "article": summary,
                        "bias_analysis": analysis_map.get(summary["article_id"]),
                        "topic_relevance": 0.1
                    }
                    general_articles.append(article_data)
            
            if general_articles:
                clusters.append({
                    "topic": "general",
                    "articles": general_articles,
                    "perspective_balance": self._analyze_cluster_perspective(general_articles),
                    "priority": len(general_articles)
                })
            
            # Sort clusters by priority (most articles first)
            clusters.sort(key=lambda x: x["priority"], reverse=True)
            
            logger.info(f"[CLUSTER] Created {len(clusters)} topic clusters from {len(valid_summaries)} summaries")
            return clusters
            
        except Exception as e:
            logger.error(f"[ERROR] Article clustering failed: {str(e)}")
            import traceback
            logger.error(f"[TRACE] {traceback.format_exc()}")
            
            # Fallback: Create safe cluster from valid articles only
            valid_summaries = []
            for s in summaries:
                if (s and isinstance(s, dict) and 
                    s.get("article_id") and 
                    s.get("article_title") and 
                    s.get("summary")):
                    valid_summaries.append(s)
            
            if not valid_summaries:
                logger.warning("[FALLBACK] No valid summaries available for clustering")
                return []
            
            analysis_map = {
                a["article_id"]: a 
                for a in bias_analyses 
                if a and isinstance(a, dict) and a.get("article_id")
            }
            
            all_articles = [{
                "article": summary,
                "bias_analysis": analysis_map.get(summary["article_id"]),
                "topic_relevance": 0.1
            } for summary in valid_summaries]
            
            logger.info(f"[FALLBACK] Created single cluster with {len(valid_summaries)} articles")
            
            return [{
                "topic": "all_articles",
                "articles": all_articles,
                "perspective_balance": {"left": 0, "center": 0, "right": 0, "unknown": len(valid_summaries)},
                "priority": len(valid_summaries)
            }]
    
    async def _generate_newsletter_sections(self, clusters: List[Dict], template: Dict, user_preferences: Dict) -> Dict[str, Any]:
        """Generate all newsletter sections based on template"""
        try:
            sections = {}
            
            for section_name in template["sections"]:
                try:
                    if section_name == "header":
                        sections[section_name] = await self._generate_header_section(clusters, user_preferences)
                    elif section_name == "top_stories":
                        sections[section_name] = await self._generate_top_stories_section(clusters)
                    elif section_name == "quick_briefs":
                        sections[section_name] = await self._generate_quick_briefs_section(clusters)
                    elif section_name == "analysis_insights":
                        sections[section_name] = await self._generate_analysis_section(clusters)
                    elif section_name == "lead_story":
                        sections[section_name] = await self._generate_lead_story_section(clusters)
                    else:
                        sections[section_name] = await self._generate_generic_section(section_name, clusters)
                        
                except Exception as e:
                    logger.warning(f"Section {section_name} generation failed: {str(e)}")
                    sections[section_name] = self._create_fallback_section(section_name)
            
            return sections
            
        except Exception as e:
            logger.error(f"Section generation failed: {str(e)}")
            return self._create_fallback_sections(template["sections"])
    
    async def _generate_header_section(self, clusters: List[Dict], user_preferences: Dict) -> Dict[str, Any]:
        """Generate newsletter header with title and summary"""
        try:
            total_articles = sum(len(cluster["articles"]) for cluster in clusters)
            top_topics = [cluster["topic"] for cluster in clusters[:3]]
            
            header_prompt = f"""Create an engaging newsletter header for a news digest covering {total_articles} articles.

Main topics: {', '.join(top_topics)}
Date: {datetime.now().strftime('%B %d, %Y')}

Create a compelling title and 2-3 sentence overview that highlights the key themes."""

            header_content = await azure_clients.create_chat_completion(
                client_type="gpt4",
                messages=[
                    {"role": "system", "content": "You are an expert newsletter writer creating engaging headers."},
                    {"role": "user", "content": header_prompt}
                ],
                model_deployment=self.model_deployment,
                max_tokens=200,
                temperature=0.7
            )
            
            return {
                "title": "AI News Digest" if not header_content else header_content.split('\n')[0].replace('#', '').strip(),
                "overview": header_content if header_content else f"Today's digest covers {total_articles} stories across {len(clusters)} key topics.",
                "date": datetime.now().strftime('%B %d, %Y'),
                "article_count": total_articles,
                "top_topics": top_topics
            }
            
        except Exception as e:
            logger.error(f"Header generation failed: {str(e)}")
            return {
                "title": "AI News Digest",
                "overview": "Your balanced news summary for today.",
                "date": datetime.now().strftime('%B %d, %Y'),
                "article_count": sum(len(cluster["articles"]) for cluster in clusters),
                "top_topics": [cluster["topic"] for cluster in clusters[:2]]
            }
    
    async def _generate_top_stories_section(self, clusters: List[Dict]) -> Dict[str, Any]:
        """Generate top stories section with balanced perspectives"""
        try:
            # Get top articles from highest priority clusters
            top_articles = []
            for cluster in clusters[:3]:  # Top 3 clusters
                cluster_articles = sorted(
                    cluster["articles"],
                    key=lambda x: len(x["article"]["summary"]),
                    reverse=True
                )[:2]  # Top 2 articles per cluster
                top_articles.extend(cluster_articles)
            
            # Generate story summaries with balanced perspectives
            stories = []
            for article_data in top_articles[:6]:  # Max 6 top stories
                story_summary = await self._generate_story_summary(article_data)
                if story_summary:
                    stories.append(story_summary)
            
            return {
                "title": "Top Stories",
                "introduction": "Today's most important developments with balanced perspectives.",
                "stories": stories,
                "total_stories": len(stories)
            }
            
        except Exception as e:
            logger.error(f"Top stories generation failed: {str(e)}")
            return {
                "title": "Top Stories",
                "introduction": "Key developments from today's news.",
                "stories": [],
                "total_stories": 0
            }
    
    async def _generate_story_summary(self, article_data: Dict) -> Optional[Dict[str, Any]]:
        """Generate a balanced summary for a single story"""
        try:
            # ✅ FIX: Comprehensive validation
            if not article_data or not isinstance(article_data, dict):
                logger.warning("[SKIP] Invalid article_data structure")
                return None
                
            article = article_data.get("article")
            if not article or not isinstance(article, dict):
                logger.warning("[SKIP] No valid article in article_data")
                return None
                
            # Validate required fields
            article_id = article.get("article_id", "unknown")
            title = article.get("article_title", "")
            summary = article.get("summary", "")
            bias_analysis = article_data.get("bias_analysis", {})
            
            if not title:
                logger.warning(f"[SKIP] Article {article_id}: Missing title")
                return None
                
            if not summary:
                logger.warning(f"[SKIP] Article {article_id}: Missing summary")
                return None
            
            # Ensure minimum content length
            if len(summary.strip()) < 20:
                logger.warning(f"[SKIP] Article {article_id}: Summary too short ({len(summary)} chars)")
                return None
            
            # Generate story prompt
            story_prompt = f"""Create a balanced news story summary based on this article:

TITLE: {title}
SUMMARY: {summary}

Create an engaging, balanced summary that:
1. Presents key facts objectively
2. Highlights why this story matters
3. Is 2-3 paragraphs maximum
4. Maintains journalistic neutrality"""

            # Call GPT-4 for story generation
            try:
                story_content = await azure_clients.create_chat_completion(
                    client_type="gpt4",
                    messages=[
                        {"role": "system", "content": NEWSLETTER_PROMPTS["system"]},
                        {"role": "user", "content": story_prompt}
                    ],
                    model_deployment=self.model_deployment,
                    max_tokens=400,
                    temperature=0.4
                )
            except Exception as api_error:
                logger.error(f"[API-ERROR] Story generation for {article_id}: {str(api_error)}")
                # Use original summary as fallback
                story_content = summary
            
            # Validate generated content
            if not story_content or not isinstance(story_content, str):
                logger.warning(f"[FALLBACK] Article {article_id}: Invalid story content, using original summary")
                story_content = summary
            
            if len(story_content.strip()) < 50:
                logger.warning(f"[FALLBACK] Article {article_id}: Generated story too short, using original")
                story_content = summary
            
            # Create story object with validated data
            return {
                "headline": title,
                "summary": story_content.strip(),
                "original_source": article.get('source', 'Unknown'),
                "bias_indicators": {
                    "leaning": bias_analysis.get('political_leaning', 'unknown') if bias_analysis else 'unknown',
                    "sentiment": bias_analysis.get('sentiment', 'neutral') if bias_analysis else 'neutral',
                    "factuality": bias_analysis.get('factuality_score', 0.5) if bias_analysis else 0.5
                },
                "perspective_note": self._generate_perspective_note(bias_analysis) if bias_analysis else "Perspective analysis unavailable"
            }
            
        except Exception as e:
            logger.warning(f"[ERROR] Story summary generation failed: {str(e)}")
            return None
    
    async def _generate_quick_briefs_section(self, clusters: List[Dict]) -> Dict[str, Any]:
        """Generate quick briefs for shorter updates"""
        try:
            briefs = []
            
            # Get articles from all clusters for briefs
            all_articles = []
            for cluster in clusters:
                all_articles.extend(cluster["articles"])
            
            # Select diverse articles for briefs
            selected_articles = all_articles[:8]  # Max 8 briefs
            
            for article_data in selected_articles:
                article = article_data["article"]
                brief = await self._generate_quick_brief(article)
                if brief:
                    briefs.append(brief)
            
            return {
                "title": "Quick Briefs",
                "introduction": "Rapid updates on other important stories.",
                "briefs": briefs,
                "total_briefs": len(briefs)
            }
            
        except Exception as e:
            logger.error(f"Quick briefs generation failed: {str(e)}")
            return {
                "title": "Quick Briefs", 
                "introduction": "Other important updates.",
                "briefs": [],
                "total_briefs": 0
            }
    
    async def _generate_quick_brief(self, article: Dict) -> Optional[Dict[str, Any]]:
        """Generate a quick brief for an article"""
        try:
            brief_prompt = f"""Create a very brief (1-2 sentence) update for this news story:

TITLE: {article['article_title']}
CONTENT: {article['summary'][:300]}...

Keep it extremely concise while capturing the essential information."""

            brief_content = await azure_clients.create_chat_completion(
                client_type="gpt35",  # Use cheaper model for briefs
                messages=[
                    {"role": "system", "content": "Create extremely concise news briefs."},
                    {"role": "user", "content": brief_prompt}
                ],
                model_deployment=settings.AZURE_GPT35_DEPLOYMENT,
                max_tokens=100,
                temperature=0.2
            )
            
            if brief_content:
                return {
                    "headline": article['article_title'],
                    "brief": brief_content.strip(),
                    "source": article.get('source', 'Unknown')
                }
            
            return None
            
        except Exception as e:
            logger.warning(f"Quick brief generation failed: {str(e)}")
            return None
    
    async def _generate_analysis_section(self, clusters: List[Dict]) -> Dict[str, Any]:
        """Generate meaningful analysis and insights based on actual content"""
        try:
            # Extract all articles from clusters for analysis
            all_articles = []
            for cluster in clusters:
                all_articles.extend(cluster.get("articles", []))
            
            if not all_articles:
                return {
                    "title": "Analysis & Insights",
                    "content": "No articles available for analysis.",
                    "key_takeaways": []
                }
            
            # Analyze content patterns
            content_analysis = await self._analyze_content_patterns(all_articles)
            industry_trends = await self._extract_industry_trends(all_articles)
            sentiment_patterns = self._analyze_sentiment_patterns(all_articles)
            
            # Create specific, data-driven analysis
            analysis_prompt = f"""Based on analysis of {len(all_articles)} recent news articles, provide specific, actionable insights:

CONTENT ANALYSIS:
{json.dumps(content_analysis, indent=2)}

INDUSTRY TRENDS:
{json.dumps(industry_trends, indent=2)}

SENTIMENT PATTERNS:
{json.dumps(sentiment_patterns, indent=2)}

Provide 3-4 specific insights that:
1. Identify actual trends and patterns in the content
2. Highlight notable business or technology developments
3. Point out emerging themes or shifts
4. Offer practical observations for readers

Be specific, data-driven, and focus on what the articles actually say rather than metadata about them."""

            analysis_content = await azure_clients.create_chat_completion(
                client_type="gpt4",
                messages=[
                    {"role": "system", "content": "You are a media analyst providing specific, data-driven insights about news content patterns and trends."},
                    {"role": "user", "content": analysis_prompt}
                ],
                model_deployment=self.model_deployment,
                max_tokens=400,
                temperature=0.5
            )
            
            return {
                "title": "Analysis & Insights",
                "content": analysis_content.strip() if analysis_content else "Analysis insights unavailable.",
                "key_takeaways": self._extract_specific_takeaways(analysis_content) if analysis_content else [],
                "content_analysis": content_analysis,
                "industry_trends": industry_trends
            }
            
        except Exception as e:
            logger.error(f"Analysis section generation failed: {str(e)}")
            return {
                "title": "Analysis & Insights",
                "content": "Detailed analysis is currently unavailable.",
                "key_takeaways": []
            }
    
    async def _analyze_content_patterns(self, articles: List[Dict]) -> Dict[str, Any]:
        """Analyze patterns in the actual article content"""
        try:
            all_titles = []
            all_summaries = []
            sources = set()
            
            for article_data in articles:
                article = article_data.get("article", {})
                all_titles.append(article.get("article_title", ""))
                all_summaries.append(article.get("summary", ""))
                sources.add(article.get("source", "Unknown"))
            
            # Analyze common themes
            themes = self._extract_common_themes(all_titles + all_summaries)
            
            # Analyze article types
            article_types = self._categorize_article_types(all_titles, all_summaries)
            
            return {
                "total_articles": len(articles),
                "sources_covered": list(sources),
                "common_themes": themes,
                "article_categories": article_types,
                "avg_title_length": sum(len(title) for title in all_titles) / len(all_titles) if all_titles else 0,
                "avg_summary_length": sum(len(summary) for summary in all_summaries) / len(all_summaries) if all_summaries else 0
            }
            
        except Exception as e:
            logger.warning(f"Content pattern analysis failed: {str(e)}")
            return {"error": "Content analysis unavailable"}
    
    async def _extract_industry_trends(self, articles: List[Dict]) -> Dict[str, Any]:
        """Extract specific industry trends from article content"""
        try:
            tech_keywords = {
                "ai_ml": ["ai", "artificial intelligence", "machine learning", "neural", "llm", "gpt"],
                "hardware": ["chip", "processor", "modem", "hardware", "device", "smartphone"],
                "software": ["software", "app", "application", "update", "release", "beta"],
                "business": ["funding", "valuation", "startup", "investment", "backing", "valuation"],
                "entertainment": ["studio", "animation", "series", "entertainment", "streaming"]
            }
            
            trend_counts = {category: 0 for category in tech_keywords.keys()}
            specific_trends = []
            
            for article_data in articles:
                article = article_data.get("article", {})
                content = f"{article.get('article_title', '')} {article.get('summary', '')}".lower()
                
                # Count trends by category
                for category, keywords in tech_keywords.items():
                    if any(keyword in content for keyword in keywords):
                        trend_counts[category] += 1
                
                # Extract specific company/technology mentions
                companies = ["google", "mediatek", "qualcomm", "android", "pixel", "tensor", "gemini"]
                mentioned_companies = [company for company in companies if company in content]
                if mentioned_companies:
                    specific_trends.append({
                        "article": article.get("article_title", "")[:50],
                        "companies": mentioned_companies,
                        "trends": list(tech_keywords.keys())[:2]  # Top 2 trends for this article
                    })
            
            # Identify dominant trends
            dominant_trends = sorted([(k, v) for k, v in trend_counts.items() if v > 0], 
                                   key=lambda x: x[1], reverse=True)[:3]
            
            return {
                "trend_distribution": trend_counts,
                "dominant_trends": dominant_trends,
                "specific_mentions": specific_trends[:5],  # Top 5 specific mentions
                "total_trend_mentions": sum(trend_counts.values())
            }
            
        except Exception as e:
            logger.warning(f"Industry trend extraction failed: {str(e)}")
            return {"error": "Trend analysis unavailable"}
    
    def _analyze_sentiment_patterns(self, articles: List[Dict]) -> Dict[str, Any]:
        """Analyze sentiment patterns in articles"""
        try:
            sentiment_keywords = {
                "positive": ["launch", "new", "success", "growth", "innovation", "breakthrough", "partnership"],
                "negative": ["challenge", "issue", "problem", "delay", "competition", "replaces", "switch from"],
                "neutral": ["report", "testing", "evaluating", "potential", "could", "may", "considering"]
            }
            
            sentiment_counts = {sentiment: 0 for sentiment in sentiment_keywords.keys()}
            
            for article_data in articles:
                article = article_data.get("article", {})
                content = f"{article.get('article_title', '')} {article.get('summary', '')}".lower()
                
                for sentiment, keywords in sentiment_keywords.items():
                    if any(keyword in content for keyword in keywords):
                        sentiment_counts[sentiment] += 1
            
            # Get bias analysis data if available
            bias_data = []
            for article_data in articles:
                bias_analysis = article_data.get("bias_analysis", {})
                if bias_analysis:
                    bias_data.append({
                        "leaning": bias_analysis.get("political_leaning", "unknown"),
                        "sentiment": bias_analysis.get("sentiment", "unknown"),
                        "factuality": bias_analysis.get("factuality_score", 0.5)
                    })
            
            return {
                "sentiment_distribution": sentiment_counts,
                "bias_analysis_summary": {
                    "total_analyzed": len(bias_data),
                    "average_factuality": sum(d.get("factuality", 0) for d in bias_data) / len(bias_data) if bias_data else 0
                } if bias_data else {"total_analyzed": 0}
            }
            
        except Exception as e:
            logger.warning(f"Sentiment pattern analysis failed: {str(e)}")
            return {"error": "Sentiment analysis unavailable"}
    
    def _extract_common_themes(self, texts: List[str]) -> List[str]:
        """Extract common themes from article titles and summaries"""
        try:
            # Simple keyword-based theme extraction
            theme_keywords = {
                "Technology Innovation": ["ai", "artificial intelligence", "machine learning", "innovation", "technology"],
                "Business & Startups": ["startup", "funding", "valuation", "backing", "investment", "business"],
                "Product Launches": ["launch", "release", "new", "announce", "upcoming"],
                "Industry Shifts": ["shift", "change", "replaces", "switch", "transition", "competition"],
                "Entertainment & Media": ["studio", "animation", "series", "entertainment", "media"]
            }
            
            theme_counts = {theme: 0 for theme in theme_keywords.keys()}
            
            for text in texts:
                text_lower = text.lower()
                for theme, keywords in theme_keywords.items():
                    if any(keyword in text_lower for keyword in keywords):
                        theme_counts[theme] += 1
            
            # Return top 3 themes
            return [theme for theme, count in sorted(theme_counts.items(), key=lambda x: x[1], reverse=True)[:3] if count > 0]
            
        except Exception as e:
            logger.warning(f"Theme extraction failed: {str(e)}")
            return ["Theme analysis unavailable"]
    
    def _categorize_article_types(self, titles: List[str], summaries: List[str]) -> Dict[str, int]:
        """Categorize articles by type"""
        try:
            categories = {
                "Product News": 0,
                "Business Development": 0, 
                "Technology Innovation": 0,
                "Company Strategy": 0,
                "Industry Analysis": 0
            }
            
            all_texts = titles + summaries
            
            for text in all_texts:
                text_lower = text.lower()
                if any(word in text_lower for word in ["launch", "release", "new", "announce"]):
                    categories["Product News"] += 1
                elif any(word in text_lower for word in ["funding", "valuation", "investment", "backing"]):
                    categories["Business Development"] += 1
                elif any(word in text_lower for word in ["ai", "artificial intelligence", "machine learning", "innovation"]):
                    categories["Technology Innovation"] += 1
                elif any(word in text_lower for word in ["strategy", "partnership", "expansion", "shift"]):
                    categories["Company Strategy"] += 1
                elif any(word in text_lower for word in ["industry", "market", "trend", "analysis"]):
                    categories["Industry Analysis"] += 1
            
            return {k: v for k, v in categories.items() if v > 0}
            
        except Exception as e:
            logger.warning(f"Article categorization failed: {str(e)}")
            return {"Uncategorized": len(titles)}
    
    def _extract_specific_takeaways(self, analysis_content: str) -> List[str]:
        """Extract specific, actionable takeaways from analysis content"""
        try:
            if not analysis_content:
                return []
            
            # Look for numbered or bulleted points
            lines = analysis_content.split('\n')
            takeaways = []
            
            for line in lines:
                line = line.strip()
                # Look for lines that seem like key points
                if (line.startswith(('•', '-', '1.', '2.', '3.', '4.', '5.')) or 
                    (len(line) > 20 and len(line) < 200 and 
                     any(indicator in line.lower() for indicator in ['trend', 'shift', 'growth', 'emerging', 'notable', 'key', 'important']))):
                    
                    # Clean the line
                    clean_line = line.lstrip('•-123456789. ').strip()
                    if clean_line and len(clean_line) > 15:
                        takeaways.append(clean_line)
            
            return takeaways[:4]  # Return top 4 takeaways
            
        except Exception:
            return []
    
    def _analyze_cluster_perspective(self, cluster_articles: List[Dict]) -> Dict[str, int]:
        """Analyze political perspective balance in a cluster"""
        perspective_count = {"left": 0, "center": 0, "right": 0, "unknown": 0}
        
        for article_data in cluster_articles:
            bias_analysis = article_data.get("bias_analysis", {})
            leaning = bias_analysis.get("political_leaning", "unknown")
            perspective_count[leaning] = perspective_count.get(leaning, 0) + 1
        
        return perspective_count
    
    def _analyze_perspective_balance(self, clusters: List[Dict]) -> Dict[str, Any]:
        """Analyze overall perspective balance across all clusters"""
        # ✅ FIX: Handle empty clusters
        if not clusters:
            return {
                "total_articles": 0,
                "counts": {"left": 0, "center": 0, "right": 0, "unknown": 0},
                "percentages": {"left_pct": 0.0, "center_pct": 0.0, "right_pct": 0.0, "unknown_pct": 0.0},
                "balance_score": 0.0
            }
        
        total_articles = sum(len(cluster.get("articles", [])) for cluster in clusters)
        overall_balance = {"left": 0, "center": 0, "right": 0, "unknown": 0}
        
        for cluster in clusters:
            balance = cluster.get("perspective_balance", {})
            for perspective, count in balance.items():
                if perspective in overall_balance:
                    overall_balance[perspective] += count
        
        # ✅ FIX: Avoid division by zero
        if total_articles > 0:
            percentages = {
                f"{k}_pct": round((v / total_articles) * 100, 1) 
                for k, v in overall_balance.items()
            }
            balance_score = self._calculate_balance_score(overall_balance, total_articles)
        else:
            percentages = {f"{k}_pct": 0.0 for k in overall_balance.keys()}
            balance_score = 0.0
        
        return {
            "total_articles": total_articles,
            "counts": overall_balance,
            "percentages": percentages,
            "balance_score": balance_score
        }
    
    def _calculate_balance_score(self, balance: Dict[str, int], total: int) -> float:
        """Calculate a balance score (0-1) where 1 is perfectly balanced"""
        if total == 0:
            return 0.0
        
        left = balance.get("left", 0)
        right = balance.get("right", 0)
        center = balance.get("center", 0)
        
        # ✅ FIX: Avoid division by zero in left_right_balance
        max_lr = max(left, right, 1)  # Ensure at least 1 to avoid division by zero
        min_lr = min(left, right)
        left_right_balance = min_lr / max_lr if max_lr > 0 else 0.0
        
        center_ratio = center / total if total > 0 else 0.0
        
        return round((left_right_balance * 0.6 + center_ratio * 0.4), 2)
    
    def _generate_perspective_note(self, bias_analysis: Dict) -> str:
        """Generate a perspective note for a story"""
        leaning = bias_analysis.get("political_leaning", "unknown")
        sentiment = bias_analysis.get("sentiment", "neutral")
        
        notes = {
            "left": "Presents progressive perspective",
            "right": "Presents conservative perspective", 
            "center": "Balanced, centrist coverage",
            "unknown": "Perspective not clearly identified"
        }
        
        return notes.get(leaning, "Multiple perspectives considered")
    
    async def _generate_newsletter_title(self, clusters: List[Dict], template: Dict) -> str:
        """Generate an engaging newsletter title"""
        try:
            top_topics = [cluster["topic"] for cluster in clusters[:2]]
            topic_str = " & ".join(top_topics).replace('_', ' ').title()
            
            title_prompt = f"""Generate an engaging newsletter title about {topic_str} news.
            The newsletter covers {sum(len(c['articles']) for c in clusters)} stories.
            Make it compelling but professional."""

            title = await azure_clients.create_chat_completion(
                client_type="gpt4",
                messages=[
                    {"role": "system", "content": "Create engaging newsletter titles."},
                    {"role": "user", "content": title_prompt}
                ],
                model_deployment=self.model_deployment,
                max_tokens=50,
                temperature=0.8
            )
            
            return title.strip() if title else f"{template['name']} - {datetime.now().strftime('%B %d')}"
            
        except Exception as e:
            logger.warning(f"Title generation failed: {str(e)}")
            return f"{template['name']} - {datetime.now().strftime('%B %d, %Y')}"
    
    def _calculate_perspective_balance(self, clusters: List[Dict]) -> Dict[str, float]:
        """Calculate overall perspective balance percentages"""
        if not clusters:
            return {"left": 0.0, "center": 0.0, "right": 0.0, "unknown": 0.0}
        
        total_articles = sum(len(cluster.get("articles", [])) for cluster in clusters)
        
        if total_articles == 0:
            return {"left": 0.0, "center": 0.0, "right": 0.0, "unknown": 0.0}
        
        overall = {"left": 0, "center": 0, "right": 0, "unknown": 0}
        for cluster in clusters:
            balance = cluster.get("perspective_balance", {})
            for perspective, count in balance.items():
                if perspective in overall:
                    overall[perspective] += count
        
        # ✅ FIX: Safe division with proper validation
        return {k: round(v / total_articles * 100, 1) for k, v in overall.items()}
    
    def _estimate_reading_time(self, sections: Dict[str, Any]) -> int:
        """Estimate total reading time in minutes"""
        total_words = 0
        
        for section_name, section_content in sections.items():
            if isinstance(section_content, dict):
                # Count words in all text fields
                for key, value in section_content.items():
                    if isinstance(value, str):
                        total_words += len(value.split())
                    elif isinstance(value, list):
                        for item in value:
                            if isinstance(item, dict):
                                for sub_key, sub_value in item.items():
                                    if isinstance(sub_value, str):
                                        total_words += len(sub_value.split())
        
        # Average reading speed: 200-250 words per minute
        return max(1, total_words // 200)
    
    async def _validate_newsletter(self, newsletter: Dict[str, Any]) -> Dict[str, Any]:
        """Validate newsletter quality and completeness"""
        errors = []
        warnings = []
        
        # Check required sections
        required_sections = ["header", "top_stories"]
        for section in required_sections:
            if section not in newsletter.get("sections", {}):
                errors.append(f"Missing required section: {section}")
        
        # Check content quality
        sections = newsletter.get("sections", {})
        if "top_stories" in sections and len(sections["top_stories"].get("stories", [])) < 2:
            warnings.append("Fewer than 2 top stories generated")
        
        if "quick_briefs" in sections and len(sections["quick_briefs"].get("briefs", [])) < 3:
            warnings.append("Limited quick briefs content")
        
        # Check perspective balance
        balance = newsletter.get("metadata", {}).get("perspective_balance", {})
        if balance.get("unknown", 0) > 50:  # More than 50% unknown perspectives
            warnings.append("High percentage of unknown perspectives")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "quality_score": 0.8 if len(errors) == 0 else 0.5
        }
    
    def _create_empty_newsletter(self) -> Dict[str, Any]:
        """Create an empty newsletter when no content is available"""
        return {
            "template": "balanced",
            "title": "News Digest - No Content Available",
            "generated_at": datetime.now().isoformat(),
            "sections": {
                "header": {
                    "title": "No Articles Available",
                    "overview": "No news articles were available for today's digest.",
                    "date": datetime.now().strftime('%B %d, %Y')
                }
            },
            "metadata": {
                "total_articles": 0,
                "articles_analyzed": 0,
                "reading_time": 1
            }
        }
    
    def _create_fallback_newsletter(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Create a fallback newsletter when generation fails"""
        summaries = state.get("summaries", [])
        
        return {
            "template": "balanced",
            "title": "News Digest - Limited Edition",
            "generated_at": datetime.now().isoformat(),
            "sections": {
                "header": {
                    "title": "Today's News Digest",
                    "overview": f"Covering {len(summaries)} key stories.",
                    "date": datetime.now().strftime('%B %d, %Y')
                },
                "quick_briefs": {
                    "title": "Story Summaries",
                    "briefs": [
                        {
                            "headline": summary["article_title"],
                            "brief": summary["summary"][:150] + "...",
                            "source": summary.get("source", "Unknown")
                        }
                        for summary in summaries[:6]
                    ]
                }
            },
            "metadata": {
                "total_articles": len(summaries),
                "articles_analyzed": 0,
                "reading_time": max(1, len(summaries) // 2)
            }
        }
    
    async def _generate_generic_section(self, section_name: str, clusters: List[Dict]) -> Dict[str, Any]:
        """Generate a generic section for unspecified template sections"""
        return {
            "title": section_name.replace('_', ' ').title(),
            "content": f"This section would normally contain {section_name} content.",
            "note": "Section content generation failed."
        }
    
    def _create_fallback_section(self, section_name: str) -> Dict[str, Any]:
        """Create a fallback section when generation fails"""
        return {
            "title": section_name.replace('_', ' ').title(),
            "content": "Content for this section is temporarily unavailable.",
            "fallback": True
        }
    
    def _create_fallback_sections(self, section_names: List[str]) -> Dict[str, Any]:
        """Create fallback sections for all template sections"""
        return {name: self._create_fallback_section(name) for name in section_names}

# Global newsletter composer instance
newsletter_composer = NewsletterComposerAgent()