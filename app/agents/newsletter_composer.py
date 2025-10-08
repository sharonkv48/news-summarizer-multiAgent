# GPT-4
import logging
import asyncio
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import json
import traceback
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
            logger.info("🎨 Newsletter Composer: Creating newsletter")
            
            summaries = state.get("summaries", [])
            bias_analyses = state.get("bias_analyses", [])
            user_preferences = state.get("user_preferences", {})
            categories = state.get("categories", ["general"])  # Get the actual categories
            
            # Filter valid summaries
            valid_summaries = [s for s in summaries if s is not None and isinstance(s, dict)]
            
            if not valid_summaries:
                logger.warning("⚠️ No valid summaries available for newsletter creation")
                state["newsletter_content"] = self._create_empty_newsletter()
                return state
            
            # Determine newsletter template
            template_name = user_preferences.get("newsletter_template", "balanced")
            template = self.newsletter_templates.get(template_name, self.newsletter_templates["balanced"])
            
            # Cluster articles by topic and perspective
            clusters = await self._cluster_articles(summaries, bias_analyses)
            
            # Generate newsletter sections - PASS CATEGORIES to analysis
            newsletter_sections = await self._generate_newsletter_sections(clusters, template, user_preferences, categories)
            
            # Create final newsletter structure
            newsletter_content = {
                "template": template_name,
                "title": await self._generate_newsletter_title(clusters, template, categories),
                "generated_at": datetime.now().isoformat(),
                "sections": newsletter_sections,
                "metadata": {
                    "total_articles": len(valid_summaries),
                    "articles_analyzed": len(bias_analyses),
                    "clusters_created": len(clusters),
                    "perspective_balance": self._calculate_perspective_balance(clusters),
                    "reading_time": self._estimate_reading_time(newsletter_sections),
                    "categories": categories  # Include categories in metadata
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
                "total_clusters": len(clusters),
                "categories_processed": categories
            }
            
            logger.info(f"✅ Newsletter Composer: Created newsletter for categories {categories}")
            return state
            
        except Exception as e:
            logger.error(f"❌ Newsletter Composer: Newsletter creation failed: {str(e)}")
            state.setdefault("synthesis_errors", []).append(f"Newsletter creation failed: {str(e)}")
            state["newsletter_content"] = self._create_fallback_newsletter(state)
            return state

    async def _generate_comprehensive_analysis(self, clusters: List[Dict], categories: List[str]) -> Dict[str, Any]:
        """Generate comprehensive analysis that adapts to any category"""
        try:
            # Extract themes and stories
            themes_stories = self._extract_themes_and_stories(clusters)
            
            if not themes_stories:
                return self._create_fallback_analysis()
            
            # Build dynamic prompt based on actual categories
            analysis_prompt = self._build_dynamic_analysis_prompt(themes_stories, categories)
            
            analysis_content = await azure_clients.create_chat_completion(
                client_type="gpt4",
                messages=[
                    {
                        "role": "system", 
                        "content": self._get_dynamic_system_prompt(categories)
                    },
                    {
                        "role": "user", 
                        "content": analysis_prompt
                    }
                ],
                model_deployment=self.model_deployment,
                max_tokens=600,
                temperature=0.7
            )
            
            if analysis_content:
                return {
                    "title": "Analysis & Insights",
                    "content": analysis_content.strip(),
                    "key_takeaways": self._extract_insightful_takeaways(analysis_content)
                }
            
            return self._create_fallback_analysis()
            
        except Exception as e:
            logger.error(f"Comprehensive analysis failed: {str(e)}")
            return self._create_fallback_analysis()

    def _get_dynamic_system_prompt(self, categories: List[str]) -> str:
        """Generate system prompt that adapts to the selected categories"""
        category_descriptions = {
            "technology": "technology, AI, software, hardware, and digital innovation",
            "science": "scientific discoveries, research, and experimental findings", 
            "politics": "political developments, government policies, and international relations",
            "business": "business trends, economic developments, and market analysis",
            "health": "healthcare, medical research, and public health",
            "sports": "sports events, athletic achievements, and sports business",
            "entertainment": "entertainment industry, media, and cultural trends"
        }
        
        # Describe the categories in the prompt
        category_texts = []
        for category in categories:
            if category in category_descriptions:
                category_texts.append(category_descriptions[category])
            else:
                category_texts.append(category)
        
        if category_texts:
            categories_desc = " and ".join(category_texts)
        else:
            categories_desc = "various topics"
        
        return f"""You are an expert analyst specializing in {categories_desc}. Create insightful analysis that:

1. **Connects seemingly unrelated stories** to reveal bigger patterns and trends
2. **Explains the significance and real-world implications** of these developments
3. **Identifies emerging patterns** and what they might mean for the future
4. **Provides context** about why these developments matter to readers
5. **Highlights the most important insights** across all stories

Write in an engaging, accessible style for educated readers. Focus on meaningful synthesis and insight, not statistical summaries."""

    def _build_dynamic_analysis_prompt(self, themes_stories: Dict[str, List[str]], categories: List[str]) -> str:
        """Build analysis prompt that adapts to categories"""
        prompt_parts = []
        
        for theme, stories in themes_stories.items():
            prompt_parts.append(f"=== {theme.upper()} ===")
            for i, story in enumerate(stories[:3], 1):  # Limit to 3 stories per theme
                prompt_parts.append(f"{i}. {story}")
            prompt_parts.append("")
        
        stories_text = "\n".join(prompt_parts)
        
        # Dynamic guidance based on categories
        analysis_focus = self._get_analysis_focus_guidance(categories)
        
        return f"""Analyze these news stories grouped by theme:

{stories_text}

{analysis_focus}

Provide an insightful synthesis that:
1. **Connects the dots** between different stories and themes
2. **Explains the broader significance** of these developments  
3. **Highlights emerging patterns** and what they might indicate
4. **Discusses potential implications** for society, policy, or future trends
5. **Provides forward-looking perspective** on where these developments might lead

Write in an engaging, insightful style that helps readers understand the bigger picture beyond individual stories."""

    def _get_analysis_focus_guidance(self, categories: List[str]) -> str:
        """Provide category-specific guidance for the analysis"""
        focus_guides = {
            "technology": "Focus on technological innovation, digital transformation, and how these developments might shape future tech landscapes.",
            "science": "Focus on scientific significance, research implications, and how these discoveries advance human knowledge.",
            "politics": "Focus on policy implications, governance impacts, and how these developments might affect political landscapes.",
            "business": "Focus on economic implications, market trends, and business opportunities or challenges revealed.",
            "health": "Focus on healthcare implications, public health impacts, and medical advancements.",
            "sports": "Focus on athletic achievements, sports industry trends, and cultural significance.",
            "entertainment": "Focus on cultural impact, industry trends, and entertainment evolution."
        }
        
        focus_parts = []
        for category in categories:
            if category in focus_guides:
                focus_parts.append(focus_guides[category])
        
        if focus_parts:
            return "SPECIAL FOCUS: " + " ".join(focus_parts)
        else:
            return "Focus on the broader significance and implications of these developments."

    def _extract_themes_and_stories(self, clusters: List[Dict]) -> Dict[str, List[str]]:
        """Extract thematic groupings from stories with category awareness"""
        themes_stories = {}
        
        # Define theme keywords for different categories
        theme_keywords = {
            "Technology & Innovation": ['ai', 'artificial intelligence', 'machine learning', 'algorithm', 'software', 'hardware', 'digital', 'tech', 'innovation'],
            "Science & Discovery": ['research', 'study', 'scientists', 'discovery', 'experiment', 'finding', 'scientific'],
            "Politics & Policy": ['government', 'policy', 'law', 'election', 'congress', 'senate', 'administration', 'political'],
            "Business & Economy": ['business', 'company', 'market', 'economic', 'financial', 'trade', 'industry', 'startup'],
            "Health & Medicine": ['health', 'medical', 'disease', 'treatment', 'healthcare', 'medicine', 'patient', 'hospital'],
            "Environment & Climate": ['climate', 'environment', 'ecological', 'sustainability', 'pollution', 'conservation'],
            "Space & Astronomy": ['space', 'planet', 'astronomy', 'cosmic', 'nasa', 'universe', 'galaxy'],
            "Society & Culture": ['society', 'cultural', 'community', 'social', 'people', 'public'],
            "International Affairs": ['international', 'global', 'foreign', 'diplomacy', 'united nations', 'world']
        }
        
        for cluster in clusters:
            for article_data in cluster.get("articles", []):
                article = article_data.get("article", {})
                if not article or not article.get("summary"):
                    continue
                
                title = article.get("article_title", "")
                summary = article.get("summary", "")
                full_content = f"{title} {summary}".lower()
                
                # Find the best matching theme
                best_theme = "General News"
                best_score = 0
                
                for theme, keywords in theme_keywords.items():
                    score = sum(1 for keyword in keywords if keyword in full_content)
                    if score > best_score:
                        best_score = score
                        best_theme = theme
                
                if best_theme not in themes_stories:
                    themes_stories[best_theme] = []
                
                themes_stories[best_theme].append(f"{title}: {summary}")
        
        return themes_stories

    def _extract_insightful_takeaways(self, analysis_content: str) -> List[str]:
        """Extract key takeaways from analysis content"""
        # Simple extraction - you can enhance this with more sophisticated NLP
        sentences = analysis_content.split('. ')
        key_sentences = [s.strip() for s in sentences if len(s.split()) > 8 and len(s.split()) < 25]
        
        if len(key_sentences) >= 3:
            return key_sentences[:3]
        else:
            return [
                "Multiple interconnected developments shaping current landscape",
                "Emerging patterns suggest evolving trends across sectors",
                "Strategic implications for various stakeholders"
            ]

    def _create_fallback_analysis(self) -> Dict[str, Any]:
        """Create fallback analysis when generation fails"""
        return {
            "title": "Analysis & Insights",
            "content": "Comprehensive analysis is temporarily unavailable. Today's coverage spans multiple important developments worth monitoring.",
            "key_takeaways": [
                "Monitor emerging trends across key sectors",
                "Track policy and technology developments",
                "Watch for innovation and market shifts"
            ]
        }

    def _create_direct_cluster(self, valid_summaries: List[Dict], bias_analyses: List[Dict]) -> List[Dict]:
        """Create a direct cluster without any complex logic"""
        try:
            # Simple analysis mapping
            analysis_map = {}
            for analysis in bias_analyses:
                if analysis and analysis.get("article_id"):
                    analysis_map[analysis["article_id"]] = analysis
            
            # Create simple articles data
            articles_data = []
            for summary in valid_summaries:
                articles_data.append({
                    "article": summary,
                    "bias_analysis": analysis_map.get(summary["article_id"]),
                    "topic_relevance": 0.5
                })
            
            return [{
                "topic": "today_news",
                "articles": articles_data,
                "perspective_balance": {"left": 0, "center": 0, "right": 0, "unknown": len(articles_data)},
                "priority": 1,
                "size": len(articles_data)
            }]
        except Exception as e:
            logger.error(f"Direct cluster creation failed: {e}")
            return []

    async def _create_direct_newsletter(self, summaries: List[Dict], bias_analyses: List[Dict], user_preferences: Dict) -> Dict[str, Any]:
        """Create newsletter directly from summaries when clustering fails"""
        try:
            template_name = user_preferences.get("newsletter_template", "balanced")
            template = self.newsletter_templates.get(template_name, self.newsletter_templates["balanced"])
            
            # Create simple sections directly from summaries
            sections = await self._generate_direct_sections(summaries, bias_analyses, template)
            
            return {
                "template": template_name,
                "title": await self._generate_direct_title(summaries, template),
                "generated_at": datetime.now().isoformat(),
                "sections": sections,
                "metadata": {
                    "total_articles": len(summaries),
                    "articles_analyzed": len(bias_analyses),
                    "clusters_created": 0,
                    "reading_time": self._estimate_direct_reading_time(sections)
                }
            }
        except Exception as e:
            logger.error(f"Direct newsletter creation failed: {e}")
            return self._create_empty_newsletter()

    async def _generate_direct_sections(self, summaries: List[Dict], bias_analyses: List[Dict], template: Dict) -> Dict[str, Any]:
        """Generate sections directly from summaries without clustering"""
        try:
            sections = {}
            analysis_map = {}
            
            # Create analysis mapping
            for analysis in bias_analyses:
                if analysis and analysis.get("article_id"):
                    analysis_map[analysis["article_id"]] = analysis
            
            for section_name in template["sections"]:
                try:
                    if section_name == "header":
                        sections[section_name] = await self._generate_direct_header(summaries)
                    elif section_name == "top_stories":
                        sections[section_name] = await self._generate_direct_top_stories(summaries, analysis_map)
                    elif section_name == "quick_briefs":
                        sections[section_name] = await self._generate_direct_quick_briefs(summaries, analysis_map)
                    elif section_name == "analysis_insights":
                        sections[section_name] = await self._generate_direct_analysis(summaries, analysis_map)
                    else:
                        sections[section_name] = await self._generate_generic_section(section_name, [])
                        
                except Exception as e:
                    logger.warning(f"Direct section {section_name} generation failed: {str(e)}")
                    sections[section_name] = self._create_fallback_section(section_name)
            
            return sections
            
        except Exception as e:
            logger.error(f"Direct section generation failed: {str(e)}")
            return self._create_fallback_sections(template["sections"])

    async def _generate_direct_header(self, summaries: List[Dict]) -> Dict[str, Any]:
        """Generate header directly from summaries"""
        return {
            "title": "Today's News Digest",
            "overview": f"Direct coverage of {len(summaries)} important stories.",
            "date": datetime.now().strftime('%B %d, %Y'),
            "article_count": len(summaries),
            "top_topics": ["Today's News"]
        }

    async def _generate_direct_top_stories(self, summaries: List[Dict], analysis_map: Dict) -> Dict[str, Any]:
        """Generate top stories directly from summaries"""
        try:
            stories = []
            for summary in summaries[:6]:  # Top 6 stories
                article_data = {
                    "article": summary,
                    "bias_analysis": analysis_map.get(summary["article_id"])
                }
                story_summary = await self._generate_story_summary(article_data)
                if story_summary:
                    stories.append(story_summary)
            
            return {
                "title": "Top Stories",
                "introduction": f"Today's {len(stories)} most important developments.",
                "stories": stories,
                "total_stories": len(stories)
            }
        except Exception as e:
            logger.error(f"Direct top stories failed: {e}")
            return {
                "title": "Top Stories",
                "introduction": "Key developments from today's news.",
                "stories": [],
                "total_stories": 0
            }

    async def _generate_direct_quick_briefs(self, summaries: List[Dict], analysis_map: Dict) -> Dict[str, Any]:
        """Generate quick briefs directly from summaries"""
        try:
            briefs = []
            for summary in summaries[:8]:  # Up to 8 briefs
                article_data = {
                    "article": summary,
                    "bias_analysis": analysis_map.get(summary["article_id"])
                }
                brief = await self._generate_quick_brief(article_data)
                if brief:
                    briefs.append(brief)
            
            return {
                "title": "Quick Briefs",
                "introduction": f"Additional updates on {len(briefs)} stories.",
                "briefs": briefs,
                "total_briefs": len(briefs)
            }
        except Exception as e:
            logger.error(f"Direct quick briefs failed: {e}")
            return {
                "title": "Quick Briefs",
                "introduction": "Brief updates are available.",
                "briefs": [],
                "total_briefs": 0
            }

    async def _generate_direct_analysis(self, summaries: List[Dict], analysis_map: Dict) -> Dict[str, Any]:
        """Generate analysis directly from summaries"""
        try:
            real_stats = self._collect_direct_statistics(summaries, analysis_map)
            
            analysis_content = await azure_clients.create_chat_completion(
                client_type="gpt4",
                messages=[
                    {
                        "role": "system", 
                        "content": "Provide brief analysis based on the provided news statistics."
                    },
                    {
                        "role": "user", 
                        "content": f"Analyze this news coverage: {json.dumps(real_stats, indent=2)}"
                    }
                ],
                model_deployment=self.model_deployment,
                max_tokens=300,
                temperature=0.3
            )
            
            return {
                "title": "Analysis & Insights",
                "content": analysis_content if analysis_content else "Analysis of today's coverage patterns.",
                "key_takeaways": [
                    f"Covering {len(summaries)} diverse stories",
                    "Multiple perspectives represented",
                    "Comprehensive news digest"
                ],
                "data_quality": "direct"
            }
        except Exception as e:
            logger.error(f"Direct analysis failed: {e}")
            return {
                "title": "Analysis & Insights",
                "content": "Analysis based on today's coverage.",
                "key_takeaways": ["Comprehensive news coverage provided"],
                "data_quality": "basic"
            }

    def _collect_direct_statistics(self, summaries: List[Dict], analysis_map: Dict) -> Dict[str, Any]:
        """Collect statistics directly from summaries"""
        sentiment_counts = {"positive": 0, "negative": 0, "neutral": 0, "mixed": 0}
        leaning_counts = {"left": 0, "center": 0, "right": 0, "unknown": 0}
        source_counts = {}
        
        for summary in summaries:
            article_id = summary["article_id"]
            analysis = analysis_map.get(article_id, {})
            
            sentiment = analysis.get("sentiment", "neutral")
            sentiment_counts[sentiment] = sentiment_counts.get(sentiment, 0) + 1
            
            leaning = analysis.get("political_leaning", "unknown")
            leaning_counts[leaning] = leaning_counts.get(leaning, 0) + 1
            
            source = summary.get("source", "Unknown")
            source_counts[source] = source_counts.get(source, 0) + 1
        
        return {
            "total_articles": len(summaries),
            "sentiment_distribution": sentiment_counts,
            "political_leanings": leaning_counts,
            "source_diversity": len(source_counts),
            "top_sources": dict(sorted(source_counts.items(), key=lambda x: x[1], reverse=True)[:3])
        }

    async def _generate_direct_title(self, summaries: List[Dict], template: Dict) -> str:
        """Generate title directly from summaries"""
        return f"{template['name']} - {datetime.now().strftime('%B %d, %Y')}"

    def _estimate_direct_reading_time(self, sections: Dict[str, Any]) -> int:
        """Estimate reading time for direct newsletter"""
        return max(2, len(sections) * 2)  # Simple estimate

    async def _generate_newsletter_sections(self, clusters: List[Dict], template: Dict, user_preferences: Dict, categories: List[str]) -> Dict[str, Any]:
        """Generate all newsletter sections based on template and categories"""
        try:
            sections = {}
            
            for section_name in template["sections"]:
                try:
                    if section_name == "header":
                        sections[section_name] = await self._generate_header_section(clusters, user_preferences, categories)
                    elif section_name == "top_stories":
                        sections[section_name] = await self._generate_top_stories_section(clusters)
                    elif section_name == "quick_briefs":
                        sections[section_name] = await self._generate_quick_briefs_section(clusters)
                    elif section_name == "analysis_insights":
                        # PASS CATEGORIES to analysis generation
                        sections[section_name] = await self._generate_comprehensive_analysis(clusters, categories)
                    elif section_name == "lead_story":
                        sections[section_name] = await self._generate_lead_story_section(clusters)
                    elif section_name == "featured_analysis":
                        sections[section_name] = await self._generate_featured_analysis_section(clusters)
                    elif section_name == "sector_updates":
                        sections[section_name] = await self._generate_sector_updates_section(clusters)
                    elif section_name == "key_takeaways":
                        sections[section_name] = await self._generate_key_takeaways_section(clusters)
                    elif section_name == "key_developments":
                        sections[section_name] = await self._generate_key_developments_section(clusters)
                    elif section_name == "implications":
                        sections[section_name] = await self._generate_implications_section(clusters)
                    elif section_name == "actionable_insights":
                        sections[section_name] = await self._generate_actionable_insights_section(clusters)
                    elif section_name == "controversial_topics":
                        sections[section_name] = await self._generate_controversial_topics_section(clusters)
                    elif section_name == "perspective_comparison":
                        sections[section_name] = await self._generate_perspective_comparison_section(clusters)
                    elif section_name == "balanced_summary":
                        sections[section_name] = await self._generate_balanced_summary_section(clusters)
                    else:
                        sections[section_name] = await self._generate_generic_section(section_name, clusters)
                        
                except Exception as e:
                    logger.warning(f"Section {section_name} generation failed: {str(e)}")
                    sections[section_name] = self._create_fallback_section(section_name)
            
            return sections
            
        except Exception as e:
            logger.error(f"Section generation failed: {str(e)}")
            return self._create_fallback_sections(template["sections"])

    async def _generate_header_section(self, clusters: List[Dict], user_preferences: Dict, categories: List[str]) -> Dict[str, Any]:
        """Generate newsletter header with title and summary"""
        try:
            total_articles = sum(len(cluster["articles"]) for cluster in clusters)
            top_topics = [cluster["topic"] for cluster in clusters[:3]]
            
            header_prompt = f"""Create an engaging newsletter header for a news digest covering {total_articles} articles across {', '.join(categories)} categories.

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
                "top_topics": top_topics,
                "categories": categories
            }
            
        except Exception as e:
            logger.error(f"Header generation failed: {str(e)}")
            return {
                "title": "AI News Digest",
                "overview": "Your balanced news summary for today.",
                "date": datetime.now().strftime('%B %d, %Y'),
                "article_count": sum(len(cluster["articles"]) for cluster in clusters),
                "top_topics": [cluster["topic"] for cluster in clusters[:2]],
                "categories": categories
            }

    async def _generate_newsletter_title(self, clusters: List[Dict], template: Dict, categories: List[str]) -> str:
        """Generate an engaging newsletter title"""
        try:
            top_topics = [cluster["topic"] for cluster in clusters[:2]]
            topic_str = " & ".join(top_topics).replace('_', ' ').title()
            categories_str = " & ".join(categories).title()
            
            title_prompt = f"""Generate an engaging newsletter title about {topic_str} news covering {categories_str} categories.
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
            
            return title.strip() if title else f"{template['name']} - {categories_str} - {datetime.now().strftime('%B %d')}"
            
        except Exception as e:
            logger.warning(f"Title generation failed: {str(e)}")
            categories_str = " & ".join(categories).title()
            return f"{template['name']} - {categories_str} - {datetime.now().strftime('%B %d, %Y')}"

    async def _cluster_articles(self, summaries: List[Dict], bias_analyses: List[Dict]) -> List[Dict]:
        """Cluster articles by topic with comprehensive error handling"""
        try:
            # ✅ FIX: Comprehensive validation of summaries
            valid_summaries = []
            for s in summaries:
                if (s is not None and 
                    isinstance(s, dict) and 
                    s.get("article_id") and 
                    s.get("article_title") is not None and  # ✅ Check exists, even if empty
                    s.get("summary") is not None):          # ✅ Check exists, even if empty
                    valid_summaries.append(s)
                else:
                    logger.warning(f"🚫 Skipping invalid summary: {s}")
            
            logger.info(f"📋 Processing {len(valid_summaries)} valid summaries out of {len(summaries)} total")
            
            if not valid_summaries:
                logger.warning("No valid summaries for clustering")
                return []
            
            # ✅ FIX: Safe bias analysis mapping
            analysis_map = {}
            try:
                for analysis in bias_analyses:
                    if (analysis is not None and 
                        isinstance(analysis, dict) and 
                        analysis.get("article_id")):
                        analysis_map[analysis["article_id"]] = analysis
            except Exception as e:
                logger.warning(f"Failed to create analysis map: {e}")
            
            # Try advanced clustering first
            clusters = await self._advanced_topic_clustering(valid_summaries, analysis_map)
            
            # If clustering failed, use fallback
            if not clusters:
                clusters = self._fallback_topic_grouping(valid_summaries, analysis_map)
                logger.info("🔄 Using fallback topic grouping")
            
            logger.info(f"🔍 Created {len(clusters)} clusters with {sum(len(c.get('articles', [])) for c in clusters)} total articles")
            return clusters
            
        except Exception as e:
            logger.error(f"Article clustering failed: {str(e)}")
            # Emergency fallback - single cluster with all valid articles
            return self._emergency_clustering(valid_summaries, bias_analyses)

    async def _advanced_topic_clustering(self, summaries: List[Dict], analysis_map: Dict) -> List[Dict]:
        """Advanced topic clustering with comprehensive error handling"""
        try:
            # Enhanced topic definitions with weights
            topic_definitions = {
                "technology_ai": {
                    "keywords": ["ai", "artificial intelligence", "machine learning", "tech", "software", "digital", "startup", "innovation"],
                    "weight": 2.0,
                    "priority": 1
                },
                "business_finance": {
                    "keywords": ["business", "company", "market", "financial", "economic", "trade", "investment", "startup", "valuation"],
                    "weight": 1.5, 
                    "priority": 2
                },
                "politics_policy": {
                    "keywords": ["government", "policy", "law", "regulation", "political", "election", "congress", "administration"],
                    "weight": 2.0,
                    "priority": 1
                },
                "science_health": {
                    "keywords": ["science", "research", "study", "health", "medical", "medicine", "healthcare", "discovery"],
                    "weight": 1.0,
                    "priority": 3
                }
            }
            
            clusters = []
            used_articles = set()
            
            # Cluster by weighted keyword matching
            for topic_name, definition in topic_definitions.items():
                cluster_articles = []
                keywords = definition["keywords"]
                weight = definition["weight"]
                
                for summary in summaries:
                    # ✅ CRITICAL FIX: Validate summary is not None
                    if summary is None or not isinstance(summary, dict):
                        logger.warning(f"[SKIP] Invalid summary object: {summary}")
                        continue
                    
                    # ✅ FIX: Safe article ID check
                    article_id = summary.get("article_id")
                    if not article_id or article_id in used_articles:
                        continue
                        
                    # ✅ FIX: Safe content extraction with None checks
                    title = summary.get("article_title")
                    content_text = summary.get("summary")
                    
                    # ✅ CRITICAL: Handle None values before string operations
                    if title is None:
                        title = ""
                    if content_text is None:
                        content_text = ""
                        
                    content = f"{title} {content_text}".lower()
                    
                    # Weighted keyword matching
                    keyword_score = 0
                    for keyword in keywords:
                        if keyword in content:
                            keyword_score += weight
                    
                    if keyword_score >= 1.5:  # Threshold for inclusion
                        article_data = {
                            "article": summary,
                            "bias_analysis": analysis_map.get(article_id),
                            "topic_relevance": min(keyword_score / 5.0, 1.0)  # Normalize to 0-1
                        }
                        cluster_articles.append(article_data)
                        used_articles.add(article_id)
                
                if cluster_articles:
                    clusters.append({
                        "topic": topic_name,
                        "articles": cluster_articles,
                        "perspective_balance": self._analyze_cluster_perspective(cluster_articles),
                        "priority": definition["priority"],
                        "size": len(cluster_articles)
                    })
            
            return clusters
            
        except Exception as e:
            logger.error(f"Advanced clustering failed: {str(e)}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return []  # Return empty to trigger fallback

    def _fallback_topic_grouping(self, summaries: List[Dict], analysis_map: Dict) -> List[Dict]:
        """Fallback grouping when clustering fails"""
        # Simple length-based grouping for flow
        clusters = []
        
        # Group by article length (proxy for importance)
        long_articles = []
        medium_articles = []
        short_articles = []
        
        for summary in summaries:
            content_length = len(summary.get("summary", ""))
            article_data = {
                "article": summary,
                "bias_analysis": analysis_map.get(summary["article_id"])
            }
            
            if content_length > 300:
                long_articles.append(article_data)
            elif content_length > 150:
                medium_articles.append(article_data)
            else:
                short_articles.append(article_data)
        
        # Create logical flow: long (feature) -> medium (standard) -> short (briefs)
        if long_articles:
            clusters.append({
                "topic": "feature_stories",
                "articles": long_articles,
                "perspective_balance": self._analyze_cluster_perspective(long_articles),
                "priority": 1,
                "size": len(long_articles)
            })
        
        if medium_articles:
            clusters.append({
                "topic": "main_developments", 
                "articles": medium_articles,
                "perspective_balance": self._analyze_cluster_perspective(medium_articles),
                "priority": 2,
                "size": len(medium_articles)
            })
        
        if short_articles:
            clusters.append({
                "topic": "quick_updates",
                "articles": short_articles,
                "perspective_balance": self._analyze_cluster_perspective(short_articles),
                "priority": 3,
                "size": len(short_articles)
            })
        
        return clusters

    def _optimize_cluster_flow(self, clusters: List[Dict]) -> List[Dict]:
        """Optimize cluster order for better reading flow"""
        if not clusters:
            return clusters
        
        # Sort by priority and size for optimal flow
        clusters.sort(key=lambda x: (x.get("priority", 99), -x.get("size", 0)))
        
        # Ensure we have at least 2 clusters for good flow
        if len(clusters) == 1 and clusters[0]["size"] > 3:
            # Split large single cluster
            main_cluster = clusters[0]
            half_size = len(main_cluster["articles"]) // 2
            
            clusters = [
                {
                    **main_cluster,
                    "articles": main_cluster["articles"][:half_size],
                    "size": half_size,
                    "topic": f"{main_cluster['topic']}_part1"
                },
                {
                    **main_cluster, 
                    "articles": main_cluster["articles"][half_size:],
                    "size": len(main_cluster["articles"]) - half_size,
                    "topic": f"{main_cluster['topic']}_part2"
                }
            ]
        
        return clusters

    def _emergency_clustering(self, valid_summaries: List[Dict], bias_analyses: List[Dict]) -> List[Dict]:
        """Emergency clustering when everything else fails - FIXED VERSION"""
        try:
            # ✅ FIX: Safe analysis mapping
            analysis_map = {}
            if bias_analyses:
                for analysis in bias_analyses:
                    if (analysis is not None and 
                        isinstance(analysis, dict) and 
                        analysis.get("article_id")):
                        analysis_map[analysis["article_id"]] = analysis
            
            # ✅ FIX: Create articles data safely
            articles_data = []
            for summary in valid_summaries:
                if not summary or not isinstance(summary, dict):
                    continue
                    
                article_id = summary.get("article_id")
                if not article_id:
                    continue
                    
                article_data = {
                    "article": summary,
                    "bias_analysis": analysis_map.get(article_id),
                    "topic_relevance": 0.1
                }
                articles_data.append(article_data)
            
            if not articles_data:
                logger.warning("🚨 Emergency clustering: No valid articles data created")
                return []
            
            # ✅ FIX: Safe perspective balance analysis
            perspective_balance = {"left": 0, "center": 0, "right": 0, "unknown": len(articles_data)}
            try:
                for article_data in articles_data:
                    bias_analysis = article_data.get("bias_analysis", {})
                    if bias_analysis and isinstance(bias_analysis, dict):
                        leaning = bias_analysis.get("political_leaning", "unknown")
                        if leaning in perspective_balance:
                            perspective_balance[leaning] += 1
            except Exception as e:
                logger.warning(f"Failed to analyze perspective balance: {e}")
            
            cluster = {
                "topic": "all_articles",
                "articles": articles_data,
                "perspective_balance": perspective_balance,
                "priority": 1,
                "size": len(articles_data)
            }
            
            logger.info(f"🚨 Emergency clustering created 1 cluster with {len(articles_data)} articles")
            return [cluster]
            
        except Exception as e:
            logger.error(f"🚨 Emergency clustering failed: {e}")
            # Ultimate fallback - return empty to trigger newsletter creation with summaries
            return []
    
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
        """Generate quick briefs with comprehensive error handling"""
        try:
            briefs = []
            used_article_ids = set()
            
            # ✅ FIX: Safe extraction of articles from clusters
            all_articles_data = []
            for cluster in clusters:
                articles = cluster.get("articles", [])
                for article_data in articles:
                    if (article_data and 
                        isinstance(article_data, dict) and 
                        article_data.get("article") and
                        article_data["article"].get("article_id")):
                        
                        article_id = article_data["article"]["article_id"]
                        if article_id not in used_article_ids:
                            all_articles_data.append(article_data)
                            used_article_ids.add(article_id)
            
            # ✅ FIX: Limit and process articles safely
            selected_articles = all_articles_data[:8]  # Max 8 briefs
            
            # Generate briefs with error handling
            for article_data in selected_articles:
                try:
                    brief = await self._generate_quick_brief(article_data)
                    if brief:
                        briefs.append(brief)
                except Exception as e:
                    logger.warning(f"Failed to generate brief for article: {e}")
                    continue
            
            return {
                "title": "Quick Briefs",
                "introduction": f"Additional updates on {len(briefs)} important stories." if briefs else "No additional briefs available.",
                "briefs": briefs,
                "total_briefs": len(briefs)
            }
            
        except Exception as e:
            logger.error(f"Quick briefs section generation failed: {str(e)}")
            return {
                "title": "Quick Briefs", 
                "introduction": "Brief updates are temporarily unavailable.",
                "briefs": [],
                "total_briefs": 0
            }
    
    async def _generate_quick_brief(self, article_data: Dict) -> Optional[Dict[str, Any]]:
        """Generate a quick brief for an article with comprehensive validation"""
        try:
            # ✅ FIX: Comprehensive validation
            if not article_data or not isinstance(article_data, dict):
                logger.warning("Invalid article_data in quick brief generation")
                return None
                
            article = article_data.get("article")
            if not article or not isinstance(article, dict):
                logger.warning("No valid article found in article_data")
                return None
            
            # ✅ FIX: Safe field access with defaults
            article_id = article.get("article_id", "unknown")
            title = article.get("article_title")  # ✅ Don't use default, check if exists
            summary = article.get("summary")      # ✅ Don't use default, check if exists
            
            # ✅ FIX: Check if required fields actually exist (even if empty)
            if title is None:  # Specifically check for None, not truthiness
                logger.warning(f"Quick brief failed: article_title is None for {article_id}")
                return None
                
            if summary is None:  # Specifically check for None, not truthiness
                logger.warning(f"Quick brief failed: summary is None for {article_id}")
                return None
            
            # ✅ FIX: Ensure we have meaningful content
            if not str(title).strip() or not str(summary).strip():
                logger.warning(f"Quick brief failed: empty title or summary for {article_id}")
                return None
            
            brief_prompt = f"""Create a very brief (1-2 sentence) update for this news story:

TITLE: {title}
CONTENT: {summary[:300]}...

Keep it extremely concise while capturing the essential information."""

            brief_content = await azure_clients.create_chat_completion(
                client_type="gpt35",
                messages=[
                    {"role": "system", "content": "Create extremely concise news briefs."},
                    {"role": "user", "content": brief_prompt}
                ],
                model_deployment=settings.AZURE_GPT35_DEPLOYMENT,
                max_tokens=100,
                temperature=0.2
            )
            
            if brief_content and len(brief_content.strip()) > 10:
                return {
                    "headline": str(title).strip(),  # ✅ Ensure string
                    "brief": brief_content.strip(),
                    "source": article.get('source', 'Unknown')
                }
            
            logger.warning(f"Failed to generate valid brief content for {article_id}")
            return None
            
        except Exception as e:
            logger.warning(f"Quick brief generation failed: {str(e)}")
            return None

    def _analyze_cluster_perspective(self, cluster_articles: List[Dict]) -> Dict[str, int]:
        """Analyze political perspective balance in a cluster"""
        perspective_count = {"left": 0, "center": 0, "right": 0, "unknown": 0}
        
        for article_data in cluster_articles:
            # ✅ CRITICAL FIX: Validate article_data is not None
            if article_data is None or not isinstance(article_data, dict):
                logger.warning(f"[SKIP] Invalid article_data in perspective analysis")
                perspective_count["unknown"] += 1
                continue
                
            bias_analysis = article_data.get("bias_analysis")
            if bias_analysis is None or not isinstance(bias_analysis, dict):
                perspective_count["unknown"] += 1
                continue
                
            leaning = bias_analysis.get("political_leaning", "unknown")
            if leaning in perspective_count:
                perspective_count[leaning] = perspective_count.get(leaning, 0) + 1
            else:
                perspective_count["unknown"] += 1
        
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

    # New section implementations
    async def _generate_lead_story_section(self, clusters: List[Dict]) -> Dict[str, Any]:
        """Generate lead story section for comprehensive template"""
        try:
            # Get the most important story (first story from highest priority cluster)
            if clusters and clusters[0]["articles"]:
                lead_article = clusters[0]["articles"][0]
                story_summary = await self._generate_story_summary(lead_article)
                
                return {
                    "title": "Lead Story",
                    "story": story_summary,
                    "importance": "high",
                    "cluster_topic": clusters[0]["topic"]
                }
            return self._create_fallback_section("lead_story")
        except Exception as e:
            logger.warning(f"Lead story generation failed: {str(e)}")
            return self._create_fallback_section("lead_story")

    async def _generate_featured_analysis_section(self, clusters: List[Dict]) -> Dict[str, Any]:
        """Generate featured analysis section"""
        try:
            # Simple analysis based on cluster data
            total_articles = sum(len(cluster["articles"]) for cluster in clusters)
            analysis_text = f"This edition covers {total_articles} stories across {len(clusters)} key topics. "
            analysis_text += "The coverage focuses on providing balanced perspectives across different viewpoints."
            
            return {
                "title": "Featured Analysis",
                "content": analysis_text,
                "total_clusters": len(clusters),
                "main_topics": [cluster["topic"] for cluster in clusters[:3]]
            }
        except Exception as e:
            logger.warning(f"Featured analysis generation failed: {str(e)}")
            return self._create_fallback_section("featured_analysis")

    async def _generate_sector_updates_section(self, clusters: List[Dict]) -> Dict[str, Any]:
        """Generate sector updates section"""
        try:
            updates = []
            for cluster in clusters[:4]:  # Top 4 clusters
                if cluster["articles"]:
                    update = {
                        "sector": cluster["topic"].replace("_", " ").title(),
                        "article_count": len(cluster["articles"]),
                        "key_story": cluster["articles"][0]["article"]["article_title"]
                    }
                    updates.append(update)
            
            return {
                "title": "Sector Updates",
                "updates": updates,
                "total_sectors": len(updates)
            }
        except Exception as e:
            logger.warning(f"Sector updates generation failed: {str(e)}")
            return self._create_fallback_section("sector_updates")

    async def _generate_key_takeaways_section(self, clusters: List[Dict]) -> Dict[str, Any]:
        """Generate key takeaways section"""
        try:
            # Extract key insights from analysis
            all_articles = []
            for cluster in clusters:
                all_articles.extend(cluster.get("articles", []))
            
            analysis_content = await self._generate_comprehensive_analysis(clusters, ["general"])
            takeaways = analysis_content.get("key_takeaways", [])
            
            if not takeaways:
                takeaways = [
                    "Monitor emerging trends in key sectors",
                    "Track policy developments for potential impacts",
                    "Watch for innovation in technology and business"
                ]
            
            return {
                "title": "Key Takeaways",
                "takeaways": takeaways,
                "summary": f"{len(takeaways)} key insights from today's coverage"
            }
        except Exception as e:
            logger.warning(f"Key takeaways generation failed: {str(e)}")
            return self._create_fallback_section("key_takeaways")

    async def _generate_key_developments_section(self, clusters: List[Dict]) -> Dict[str, Any]:
        """Generate key developments section for executive template"""
        try:
            developments = []
            for cluster in clusters[:5]:  # Top 5 clusters
                if cluster["articles"]:
                    dev = {
                        "area": cluster["topic"].replace("_", " ").title(),
                        "development": f"{len(cluster['articles'])} key stories",
                        "impact": "Medium" if len(cluster["articles"]) > 2 else "Low"
                    }
                    developments.append(dev)
            
            return {
                "title": "Key Developments",
                "developments": developments,
                "summary": f"Tracking {len(developments)} major development areas"
            }
        except Exception as e:
            logger.warning(f"Key developments generation failed: {str(e)}")
            return self._create_fallback_section("key_developments")

    async def _generate_implications_section(self, clusters: List[Dict]) -> Dict[str, Any]:
        """Generate implications section"""
        return {
            "title": "Strategic Implications",
            "content": "Current developments suggest continued evolution across key sectors. Monitor emerging trends for strategic opportunities.",
            "key_areas": [cluster["topic"].replace("_", " ").title() for cluster in clusters[:3]]
        }

    async def _generate_actionable_insights_section(self, clusters: List[Dict]) -> Dict[str, Any]:
        """Generate actionable insights section"""
        return {
            "title": "Actionable Insights",
            "insights": [
                "Monitor technology sector for emerging innovation trends",
                "Track policy developments for regulatory impacts",
                "Watch consumer sentiment indicators for market signals"
            ]
        }

    async def _generate_controversial_topics_section(self, clusters: List[Dict]) -> Dict[str, Any]:
        """Generate controversial topics section for pro/con template"""
        try:
            controversial_clusters = []
            for cluster in clusters:
                balance = cluster.get("perspective_balance", {})
                # Consider clusters with mixed perspectives as controversial
                if (balance.get("left", 0) > 0 and balance.get("right", 0) > 0):
                    controversial_clusters.append(cluster)
            
            topics = []
            for cluster in controversial_clusters[:3]:  # Top 3 controversial topics
                topics.append({
                    "topic": cluster["topic"].replace("_", " ").title(),
                    "left_perspectives": cluster["perspective_balance"].get("left", 0),
                    "right_perspectives": cluster["perspective_balance"].get("right", 0),
                    "total_articles": len(cluster["articles"])
                })
            
            return {
                "title": "Controversial Topics",
                "topics": topics,
                "summary": f"Covering {len(topics)} topics with diverse perspectives"
            }
        except Exception as e:
            logger.warning(f"Controversial topics generation failed: {str(e)}")
            return self._create_fallback_section("controversial_topics")

    async def _generate_perspective_comparison_section(self, clusters: List[Dict]) -> Dict[str, Any]:
        """Generate perspective comparison section"""
        return {
            "title": "Perspective Comparison",
            "content": "This section compares different viewpoints on key issues, highlighting the diversity of perspectives in today's coverage.",
            "balance_analysis": self._analyze_perspective_balance(clusters)
        }

    async def _generate_balanced_summary_section(self, clusters: List[Dict]) -> Dict[str, Any]:
        """Generate balanced summary section"""
        try:
            total_articles = sum(len(cluster["articles"]) for cluster in clusters)
            balance = self._analyze_perspective_balance(clusters)
            
            summary_text = f"Today's digest provides balanced coverage of {total_articles} stories across {len(clusters)} topics. "
            summary_text += f"The content represents diverse perspectives with a balance score of {balance.get('balance_score', 0)}."
            
            return {
                "title": "Balanced Summary",
                "content": summary_text,
                "perspective_breakdown": balance
            }
        except Exception as e:
            logger.warning(f"Balanced summary generation failed: {str(e)}")
            return self._create_fallback_section("balanced_summary")

# Global newsletter composer instance
newsletter_composer = NewsletterComposerAgent()