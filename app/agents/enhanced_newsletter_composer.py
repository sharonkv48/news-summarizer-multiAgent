import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import json

from ..core.clients import azure_clients
from ..core.config import settings
from ..utils.logger import logger

class EnhancedNewsletterComposer:
    """Creates sophisticated newsletters with patterns, context, and voice"""
    
    def __init__(self):
        self.model_deployment = settings.AZURE_GPT4_DEPLOYMENT
        self.newsletter_templates = {
            "analytical": {
                "name": "Analytical Digest",
                "description": "Deep analysis with patterns and context",
                "sections": ["executive_insight", "trend_watch", "deep_context", "enhanced_stories", "key_takeaways"]
            },
            "narrative": {
                "name": "Narrative Report", 
                "description": "Story-driven with strong editorial voice",
                "sections": ["voice_intro", "featured_analysis", "story_connections", "voiced_briefs", "closing_thoughts"]
            },
            "comprehensive": {
                "name": "Comprehensive Brief",
                "description": "Complete coverage with all enhancements",
                "sections": ["executive_summary", "pattern_analysis", "context_spotlight", "voiced_stories", "strategic_implications"]
            },
            "progressive": {
                "name": "Progressive Digest",
                "description": "Summaries first, then enhanced analysis",
                "sections": ["quick_briefs", "enhanced_analysis"]
            },
            "smart_distribution": {
                "name": "Smart Digest",
                "description": "Intelligent content distribution to avoid duplicates",
                "sections": ["top_stories", "quick_briefs", "enhanced_analysis"]
            },
            "dual_output": {
                "name": "Comprehensive Digest",
                "description": "Both basic and enhanced content in one newsletter",
                "sections": ["header", "top_stories", "quick_briefs", "analysis_insights", "enhanced_analysis"]
            }
        }
    
    async def create_enhanced_newsletter(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Create newsletter with BOTH basic and enhanced content"""
        try:
            logger.info("🎨 Enhanced Newsletter Composer: Creating dual-output newsletter")
            
            # First, get the basic newsletter (with deduplication)
            from .newsletter_composer import newsletter_composer
            basic_state = await newsletter_composer.create_newsletter(state)
            basic_newsletter = basic_state.get("newsletter_content", {})
            
            # Then generate enhanced analysis
            voiced_content = state.get("voiced_content", {})
            pattern_analyses = state.get("pattern_analyses", [])
            context_analyses = state.get("context_analyses", {})
            
            enhanced_section = await self._generate_enhanced_analysis_sections(
                voiced_content, pattern_analyses, context_analyses
            )
            
            # Create dual newsletter structure
            newsletter_content = {
                "template": "dual_output",
                "title": await self._generate_enhanced_title(voiced_content, pattern_analyses, {"name": "Comprehensive Digest"}),
                "generated_at": datetime.now().isoformat(),
                "sections": {
                    # Basic newsletter sections (no repetitions)
                    **basic_newsletter.get("sections", {}),
                    # Enhanced analysis as separate section
                    "enhanced_analysis": enhanced_section
                },
                "output_types": {
                    "basic_newsletter": True,
                    "enhanced_analysis": len(pattern_analyses) > 0,
                    "deduplication_applied": True
                },
                "enhancements": {
                    "patterns_included": len(pattern_analyses),
                    "context_applied": bool(context_analyses),
                    "voice_profile": voiced_content.get("voice_profile", "none"),
                    "progressive_disclosure": True
                },
                "metadata": {
                    **basic_newsletter.get("metadata", {}),
                    **self._calculate_enhanced_metrics(state)
                }
            }
            
            # Clean the newsletter data before returning
            newsletter_content = self._clean_newsletter_data(newsletter_content)
            
            # Update state with BOTH versions
            state["newsletter_content"] = basic_newsletter  # Original deduplicated
            state["enhanced_newsletter_content"] = newsletter_content  # Combined enhanced
            
            logger.info("✅ Enhanced Newsletter Composer: Created dual-output newsletter")
            return state
            
        except Exception as e:
            logger.error(f"❌ Dual newsletter creation failed: {str(e)}")
            # Fall back to basic newsletter only
            from .newsletter_composer import newsletter_composer
            return await newsletter_composer.create_newsletter(state)
    
    async def create_smart_distribution_newsletter(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Create newsletter with smart content distribution to avoid duplicates"""
        try:
            logger.info("🎨 Enhanced Newsletter Composer: Creating smart-distributed newsletter")
            
            # Get all content
            voiced_content = state.get("voiced_content", {})
            pattern_analyses = state.get("pattern_analyses", [])
            context_analyses = state.get("context_analyses", {})
            summaries = state.get("summaries", [])
            
            # Smart content distribution
            distributed_content = await self._distribute_content_smartly(
                summaries, voiced_content, context_analyses
            )
            
            # Generate basic newsletter with distributed content
            basic_newsletter = await self._create_basic_newsletter_with_distribution(
                distributed_content, state
            )
            
            # Generate enhanced sections
            enhanced_sections = await self._generate_enhanced_analysis_sections(
                voiced_content, pattern_analyses, context_analyses
            )
            
            # Merge everything
            newsletter_content = {
                "template": "smart_distribution",
                "title": await self._generate_enhanced_title(voiced_content, pattern_analyses, {"name": "Smart Digest"}),
                "generated_at": datetime.now().isoformat(),
                "sections": {
                    **basic_newsletter.get("sections", {}),
                    "enhanced_analysis": enhanced_sections
                },
                "enhancements": {
                    "patterns_included": len(pattern_analyses),
                    "context_applied": bool(context_analyses),
                    "voice_profile": voiced_content.get("voice_profile", "none"),
                    "content_distribution": "smart",
                    "articles_used": distributed_content["usage_stats"]
                },
                "metadata": self._calculate_enhanced_metrics(state)
            }
            
            # Clean the newsletter data before returning
            newsletter_content = self._clean_newsletter_data(newsletter_content)
            
            state["enhanced_newsletter_content"] = newsletter_content
            logger.info("✅ Smart distribution newsletter created")
            return state
            
        except Exception as e:
            logger.error(f"❌ Smart distribution failed: {str(e)}")
            # Fall back to basic newsletter
            from .newsletter_composer import newsletter_composer
            return await newsletter_composer.create_newsletter(state)
    
    async def _distribute_content_smartly(self, summaries: List[Dict], voiced_content: Dict, context: Dict) -> Dict[str, Any]:
        """Smartly distribute articles across sections to avoid duplication"""
        try:
            if not summaries:
                return {"top_stories": [], "quick_briefs": [], "unused": [], "usage_stats": {}}
            
            # Score and prioritize articles
            scored_articles = await self._score_articles_for_distribution(summaries, context)
            
            # Sort by score (descending)
            scored_articles.sort(key=lambda x: x["score"], reverse=True)
            
            # Distribute based on score and content type
            top_stories = []
            quick_briefs = []
            unused = []
            
            for article in scored_articles:
                article_data = article["article"]
                score = article["score"]
                content_type = article["content_type"]
                
                if score >= 8.0 and len(top_stories) < 4:
                    # High-score articles go to top stories
                    top_stories.append(article_data)
                elif score >= 5.0 and len(quick_briefs) < 6:
                    # Medium-score articles go to quick briefs
                    quick_briefs.append(article_data)
                else:
                    # Low-score or overflow articles
                    unused.append(article_data)
            
            # Ensure we have enough content
            if len(top_stories) < 2 and len(quick_briefs) > 2:
                # Move some from quick briefs to top stories
                moved = quick_briefs[:2]
                top_stories.extend(moved)
                quick_briefs = quick_briefs[2:]
            
            return {
                "top_stories": top_stories,
                "quick_briefs": quick_briefs, 
                "unused": unused,
                "usage_stats": {
                    "total_articles": len(summaries),
                    "top_stories_used": len(top_stories),
                    "quick_briefs_used": len(quick_briefs),
                    "unused_articles": len(unused),
                    "distribution_efficiency": (len(top_stories) + len(quick_briefs)) / len(summaries) if summaries else 0
                }
            }
            
        except Exception as e:
            logger.error(f"Smart distribution failed: {str(e)}")
            # Fallback: use first few for top stories, rest for briefs
            return {
                "top_stories": summaries[:3],
                "quick_briefs": summaries[3:6],
                "unused": summaries[6:],
                "usage_stats": {"fallback_used": True}
            }
    
    async def _score_articles_for_distribution(self, summaries: List[Dict], context: Dict) -> List[Dict]:
        """Score articles for smart distribution across sections"""
        try:
            scored_articles = []
            context_map = {ctx['article_id']: ctx for ctx in context.get('articles', [])}
            
            for summary in summaries:
                if not summary or not summary.get("article_title"):
                    continue
                    
                score = 0.0
                content_type = "standard"
                
                # Base score from content quality
                content = f"{summary.get('article_title', '')} {summary.get('summary', '')}"
                score += min(10.0, len(content) / 50)  # Longer content gets higher score
                
                # Boost for important keywords
                important_keywords = ['breaking', 'exclusive', 'major', 'significant', 'crisis', 'deal', 'merger']
                title_lower = summary.get('article_title', '').lower()
                for keyword in important_keywords:
                    if keyword in title_lower:
                        score += 2.0
                
                # Boost for context availability
                if summary.get('article_id') in context_map:
                    score += 3.0
                    content_type = "analytical"
                
                # Boost for complex topics
                complex_topics = ['regulation', 'policy', 'analysis', 'strategy', 'economic']
                if any(topic in content.lower() for topic in complex_topics):
                    score += 2.0
                    content_type = "complex"
                
                # Penalty for very short content (better for briefs)
                if len(summary.get('summary', '')) < 100:
                    score -= 1.0
                    content_type = "brief"
                
                # Penalty for simple/newsy content (better for briefs)
                simple_indicators = ['update', 'report', 'announce', 'launch', 'release']
                if any(indicator in content.lower() for indicator in simple_indicators):
                    score -= 1.0
                    content_type = "news_update"
                
                # Ensure score is within bounds
                score = max(1.0, min(10.0, score))
                
                scored_articles.append({
                    "article": summary,
                    "score": score,
                    "content_type": content_type,
                    "title": summary.get('article_title', '')
                })
            
            return scored_articles
            
        except Exception as e:
            logger.error(f"Article scoring failed: {str(e)}")
            # Fallback: simple scoring by content length
            return [
                {
                    "article": summary,
                    "score": min(10.0, len(summary.get('summary', '')) / 30),
                    "content_type": "standard",
                    "title": summary.get('article_title', '')
                }
                for summary in summaries if summary
            ]
    
    async def _create_basic_newsletter_with_distribution(self, distributed_content: Dict, state: Dict) -> Dict[str, Any]:
        """Create basic newsletter using smartly distributed content"""
        try:
            from .newsletter_composer import NewsletterComposer
            basic_composer = NewsletterComposer()
            
            # Create mock state with distributed content
            mock_state = state.copy()
            mock_state["processed_articles"] = distributed_content["top_stories"] + distributed_content["quick_briefs"]
            
            # Let the basic composer work with our distributed content
            basic_state = await basic_composer.create_newsletter(mock_state)
            basic_newsletter = basic_state.get("newsletter_content", {})
            
            # Override the sections with our smart distribution
            sections = basic_newsletter.get("sections", {})
            
            # Ensure top stories only use our distributed top stories
            if 'top_stories' in sections:
                sections['top_stories']['stories'] = [
                    {
                        "headline": article.get('article_title', ''),
                        "summary": article.get('summary', ''),
                        "original_source": article.get('source', 'Unknown'),
                        "bias_indicators": article.get('bias_analysis', {}).get('bias_indicators', {})
                    }
                    for article in distributed_content["top_stories"][:4]  # Limit to 4 top stories
                ]
                sections['top_stories']['total_stories'] = len(sections['top_stories']['stories'])
            
            # Ensure quick briefs only use our distributed briefs
            if 'quick_briefs' in sections:
                sections['quick_briefs']['briefs'] = [
                    {
                        "headline": article.get('article_title', ''),
                        "brief": self._create_brief_from_summary(article.get('summary', '')),
                        "source": article.get('source', 'Unknown')
                    }
                    for article in distributed_content["quick_briefs"][:6]  # Limit to 6 briefs
                ]
                sections['quick_briefs']['total_briefs'] = len(sections['quick_briefs']['briefs'])
            
            basic_newsletter["sections"] = sections
            return basic_newsletter
            
        except Exception as e:
            logger.error(f"Basic newsletter with distribution failed: {str(e)}")
            from .newsletter_composer import newsletter_composer
            return await newsletter_composer.create_newsletter(state)
    
    def _create_brief_from_summary(self, summary: str) -> str:
        """Create a brief from a full summary"""
        if not summary:
            return "Update available."
        
        # Take first sentence or first 100 characters
        sentences = summary.split('. ')
        if sentences and len(sentences[0]) > 10:
            brief = sentences[0] + '.'
        else:
            brief = summary[:100].strip()
        
        if len(summary) > len(brief):
            brief += ".."
        
        return brief
    
    async def _generate_enhanced_analysis_sections(self, voiced_content: Dict, patterns: List[Dict], context: Dict) -> Dict[str, Any]:
        """Generate all enhanced analysis sections in one collapsible section"""
        try:
            enhanced_content = "## 🚀 Enhanced Analysis\n\n"
            enhanced_content += "*For readers who want deeper insights and strategic context*\n\n"
            
            # Executive Insight
            if patterns:
                enhanced_content += "### 🎯 Executive Insight\n\n"
                voiced_patterns = voiced_content.get('patterns', [])
                display_patterns = voiced_patterns if voiced_patterns else patterns
                
                for i, pattern in enumerate(display_patterns[:2], 1):
                    pattern_text = pattern.get('voiced_description', pattern.get('description', ''))
                    enhanced_content += f"**{i}. {pattern_text}**\n\n"
            
            # Trend Watch
            trend_patterns = [p for p in patterns if p.get('type') in ['emerging_trend', 'trend', 'insight']]
            if trend_patterns:
                enhanced_content += "### 📈 Trend Watch\n\n"
                for i, pattern in enumerate(trend_patterns[:3], 1):
                    enhanced_content += f"**{pattern.get('description', 'Trend')}**\n"
                    enhanced_content += f"*Significance: {pattern.get('significance', 'medium').title()}*  \n\n"
            
            # Deep Context
            article_contexts = context.get('articles', [])
            pattern_contexts = context.get('patterns', [])
            if article_contexts or pattern_contexts:
                enhanced_content += "### 📚 Deep Context\n\n"
                
                if article_contexts:
                    enhanced_content += "**Key Article Context:**\n\n"
                    for ctx in article_contexts[:2]:
                        enhanced_content += f"• **{ctx.get('article_title', 'Article')}**: {ctx.get('context', '')}\n\n"
                
                if pattern_contexts:
                    enhanced_content += "**Pattern Context:**\n\n"
                    for ctx in pattern_contexts[:2]:
                        enhanced_content += f"• {ctx.get('context', '')}\n\n"
            
            # Strategic Takeaways
            if patterns:
                enhanced_content += "### 💡 Strategic Takeaways\n\n"
                for i, pattern in enumerate(patterns[:4], 1):
                    enhanced_content += f"{i}. {pattern.get('description', 'Insight')}\n"
            
            # ✅ FIX: Return simple structure without nested dicts
            return {
                "title": "Enhanced Analysis",
                "content": enhanced_content,
                "collapsible": True,
                "summary": f"Deep analysis with {len(patterns)} patterns and {len(article_contexts) + len(pattern_contexts)} contexts"
                # ✅ REMOVED: complex nested dictionaries that cause export issues
            }
            
        except Exception as e:
            logger.error(f"Enhanced analysis sections generation failed: {str(e)}")
            return {
                "title": "Enhanced Analysis",
                "content": "## 🚀 Enhanced Analysis\n\nDeep analytical insights are temporarily unavailable.",
                "collapsible": True,
                "fallback": True
            }
    
    def _clean_newsletter_data(self, newsletter_data: Dict[str, Any]) -> Dict[str, Any]:
        """Clean newsletter data to ensure it's exportable"""
        try:
            # Convert to JSON and back to remove any non-serializable objects
            import json
            
            def clean_dict(obj):
                if isinstance(obj, dict):
                    return {k: clean_dict(v) for k, v in obj.items() 
                           if not k.startswith('_') and not callable(v)}
                elif isinstance(obj, list):
                    return [clean_dict(item) for item in obj 
                           if not isinstance(item, type) and not callable(item)]
                elif isinstance(obj, (str, int, float, bool)) or obj is None:
                    return obj
                else:
                    # Convert other types to string
                    return str(obj)
            
            cleaned = clean_dict(newsletter_data)
            return cleaned
            
        except Exception as e:
            logger.warning(f"Newsletter cleaning failed: {str(e)}")
            return newsletter_data
    
    async def _generate_enhanced_sections(self, voiced_content: Dict, patterns: List[Dict], 
                                        context: Dict, template: Dict, user_prefs: Dict) -> Dict[str, Any]:
        """Generate all enhanced newsletter sections"""
        try:
            sections = {}
            
            for section_name in template["sections"]:
                try:
                    if section_name == "executive_insight":
                        sections[section_name] = await self._generate_executive_insight(patterns, voiced_content)
                    elif section_name == "trend_watch":
                        sections[section_name] = await self._generate_trend_watch(patterns)
                    elif section_name == "deep_context":
                        sections[section_name] = await self._generate_deep_context(context)
                    elif section_name == "enhanced_stories":
                        sections[section_name] = await self._generate_enhanced_stories(voiced_content, context)
                    elif section_name == "quick_briefs":
                        sections[section_name] = await self._generate_quick_briefs_section(voiced_content)
                    elif section_name == "key_takeaways":
                        sections[section_name] = await self._generate_key_takeaways(patterns, context)
                    elif section_name == "voice_intro":
                        sections[section_name] = await self._generate_voice_intro(voiced_content)
                    elif section_name == "featured_analysis":
                        sections[section_name] = await self._generate_featured_analysis(patterns, context)
                    elif section_name == "story_connections":
                        sections[section_name] = await self._generate_story_connections(voiced_content, patterns)
                    elif section_name == "voiced_briefs":
                        sections[section_name] = await self._generate_voiced_briefs(voiced_content)
                    elif section_name == "closing_thoughts":
                        sections[section_name] = await self._generate_closing_thoughts(patterns, voiced_content)
                    elif section_name == "executive_summary":
                        sections[section_name] = await self._generate_executive_summary(patterns, context, voiced_content)
                    elif section_name == "pattern_analysis":
                        sections[section_name] = await self._generate_pattern_analysis_section(patterns)
                    elif section_name == "context_spotlight":
                        sections[section_name] = await self._generate_context_spotlight(context)
                    elif section_name == "voiced_stories":
                        sections[section_name] = await self._generate_voiced_stories(voiced_content)
                    elif section_name == "strategic_implications":
                        sections[section_name] = await self._generate_strategic_implications(patterns, context)
                    else:
                        sections[section_name] = await self._generate_generic_enhanced_section(section_name, voiced_content)
                        
                except Exception as e:
                    logger.warning(f"Enhanced section {section_name} generation failed: {str(e)}")
                    sections[section_name] = self._create_enhanced_fallback_section(section_name)
            
            return sections
            
        except Exception as e:
            logger.error(f"Enhanced section generation failed: {str(e)}")
            return self._create_enhanced_fallback_sections(template["sections"])
    
    async def _generate_enhanced_stories(self, voiced_content: Dict, context: Dict) -> Dict[str, Any]:
        """Generate enhanced stories with voice and context"""
        try:
            voiced_summaries = voiced_content.get('summaries', [])
            context_map = {ctx['article_id']: ctx for ctx in context.get('articles', [])}
            
            enhanced_stories = []
            for summary in voiced_summaries[:4]:
                story_context = context_map.get(summary.get('article_id'))
                enhanced_stories.append({
                    "headline": summary.get('article_title', ''),
                    "summary": summary.get('voiced_summary', summary.get('summary', '')),
                    "context": story_context.get('context') if story_context else None,
                    "has_voice": 'voiced_summary' in summary,
                    "has_context": story_context is not None
                })
            
            return {
                "title": "Enhanced Stories",
                "stories": enhanced_stories,
                "voice_applied": any(s['has_voice'] for s in enhanced_stories),
                "context_included": any(s['has_context'] for s in enhanced_stories)
            }
            
        except Exception as e:
            logger.error(f"Enhanced stories generation failed: {str(e)}")
            return self._create_enhanced_fallback_section("enhanced_stories")
    
    async def _generate_quick_briefs_section(self, voiced_content: Dict) -> Dict[str, Any]:
        """Generate quick briefs section for enhanced newsletter"""
        try:
            voiced_summaries = voiced_content.get('summaries', [])
            
            # Use summaries that aren't in top stories as briefs
            briefs = []
            for summary in voiced_summaries[4:8]:  # Next 4 summaries after top stories
                if summary and summary.get('article_title'):
                    brief_text = summary.get('voiced_summary', summary.get('summary', ''))
                    # Create shorter version for briefs
                    if len(brief_text) > 150:
                        brief_text = brief_text[:147] + "..."
                    
                    briefs.append({
                        "headline": summary.get('article_title', ''),
                        "brief": brief_text,
                        "source": summary.get('source', 'Various')
                    })
            
            return {
                "title": "Quick Briefs",
                "briefs": briefs,
                "total_briefs": len(briefs)
            }
            
        except Exception as e:
            logger.error(f"Quick briefs generation failed: {str(e)}")
            return {
                "title": "Quick Briefs",
                "briefs": [],
                "message": "Quick updates will appear here when available."
            }
    
    async def _generate_executive_insight(self, patterns: List[Dict], voiced_content: Dict) -> Dict[str, Any]:
        """Generate executive insight section with actual pattern insights"""
        try:
            if patterns:
                # Use the actual voiced patterns if available
                voiced_patterns = voiced_content.get('patterns', [])
                
                insight_content = "## 🎯 Executive Insight\n\n"
                insight_content += "### This Week's Strategic Overview\n\n"
                
                # Use voiced patterns if available, otherwise use original patterns
                display_patterns = voiced_patterns if voiced_patterns else patterns
                
                for i, pattern in enumerate(display_patterns[:3], 1):
                    pattern_text = pattern.get('voiced_description', pattern.get('description', ''))
                    insight_content += f"**{pattern_text}**\n\n"
                
                insight_content += "### Why This Matters\n\n"
                insight_content += "These patterns represent significant developments that could shape market dynamics, regulatory approaches, and strategic decisions in the coming weeks.\n\n"
                insight_content += "**Strategic Implications**: Organizations should monitor these trends closely and consider their potential impact on business strategy and market positioning."
                
                return {
                    "title": "Executive Insight",
                    "content": insight_content,
                    "patterns_referenced": len(patterns),
                    "insight_level": "strategic",
                    "patterns_used": [p.get('description') for p in patterns[:3]]
                }
            
            return {
                "title": "Executive Insight", 
                "content": "## 🎯 Executive Insight\n\nOur analytical team is processing this week's developments to provide strategic insights. Check back for comprehensive analysis of emerging patterns and their implications.",
                "insight_level": "basic"
            }
            
        except Exception as e:
            logger.error(f"Executive insight generation failed: {str(e)}")
            return {
                "title": "Executive Insight",
                "content": "## 🎯 Executive Insight\n\nExecutive insights are temporarily unavailable.",
                "fallback": True
            }
    
    async def _generate_trend_watch(self, patterns: List[Dict]) -> Dict[str, Any]:
        """Generate trend watch section with actual pattern data"""
        try:
            trend_patterns = [p for p in patterns if p.get('type') in ['emerging_trend', 'trend', 'insight']]
            
            if trend_patterns:
                # Create meaningful trend content
                trends_content = "## 🔍 This Week's Key Trends\n\n"
                
                for i, pattern in enumerate(trend_patterns[:3], 1):
                    trends_content += f"**{i}. {pattern.get('description', 'Trend')}**\n"
                    trends_content += f"*Significance: {pattern.get('significance', 'medium').title()}*  \n"
                    trends_content += f"*Confidence: {pattern.get('confidence', 'medium').title()}*\n\n"
                
                return {
                    "title": "Trend Watch",
                    "content": trends_content,
                    "trends": [
                        {
                            "trend": pattern['description'],
                            "confidence": pattern.get('confidence', 'medium'),
                            "significance": pattern.get('significance', 'medium'),
                            "type": pattern.get('type', 'insight')
                        }
                        for pattern in trend_patterns[:3]
                    ],
                    "total_trends": len(trend_patterns)
                }
            
            return {
                "title": "Trend Watch",
                "content": "## 🔍 Trend Watch\n\nNo significant trends identified this week. Our analysis continues to monitor emerging patterns.",
                "trends": [],
                "message": "Monitoring emerging trends for future editions."
            }
            
        except Exception as e:
            logger.error(f"Trend watch generation failed: {str(e)}")
            return {
                "title": "Trend Watch",
                "content": "## 🔍 Trend Watch\n\nTrend analysis is temporarily unavailable.",
                "fallback": True
            }
    
    async def _generate_deep_context(self, context: Dict) -> Dict[str, Any]:
        """Generate deep context section with actual context data"""
        try:
            article_contexts = context.get('articles', [])
            pattern_contexts = context.get('patterns', [])
            
            if article_contexts or pattern_contexts:
                context_content = "## 📚 Deep Context Analysis\n\n"
                
                # Add article contexts
                if article_contexts:
                    context_content += "### Article Context\n\n"
                    for ctx in article_contexts[:2]:
                        context_content += f"**{ctx.get('article_title', 'Article')}**\n"
                        context_content += f"{ctx.get('context', 'Context analysis')}\n\n"
                
                # Add pattern contexts  
                if pattern_contexts:
                    context_content += "### Pattern Context\n\n"
                    for ctx in pattern_contexts[:2]:
                        context_content += f"**{ctx.get('pattern_description', 'Pattern')}**\n"
                        context_content += f"{ctx.get('context', 'Strategic context')}\n\n"
                
                return {
                    "title": "Deep Context",
                    "content": context_content,
                    "article_contexts": article_contexts[:2],
                    "pattern_contexts": pattern_contexts[:2],
                    "total_contexts": len(article_contexts) + len(pattern_contexts)
                }
            
            return {
                "title": "Deep Context", 
                "content": "## 📚 Deep Context\n\nContext analysis will appear here for significant developments that require historical or strategic background.",
                "message": "Context analysis available for significant developments."
            }
            
        except Exception as e:
            logger.error(f"Deep context generation failed: {str(e)}")
            return {
                "title": "Deep Context",
                "content": "## 📚 Deep Context\n\nContext analysis is temporarily unavailable.",
                "fallback": True
            }
    
    async def _generate_key_takeaways(self, patterns: List[Dict], context: Dict) -> Dict[str, Any]:
        """Generate key takeaways section with actual insights"""
        try:
            if patterns:
                # Create meaningful takeaways from patterns
                takeaways_content = "## 💡 Key Takeaways\n\n"
                
                for i, pattern in enumerate(patterns[:4], 1):
                    takeaways_content += f"**{i}. {pattern.get('description', 'Insight')}**\n"
                    if pattern.get('significance') == 'high':
                        takeaways_content += "🚨 *High Significance*\n\n"
                    else:
                        takeaways_content += "\n"
                
                return {
                    "title": "Key Takeaways",
                    "content": takeaways_content,
                    "takeaways": [p['description'] for p in patterns[:4]],
                    "source": "pattern_analysis",
                    "patterns_used": len(patterns[:4])
                }
            
            return {
                "title": "Key Takeaways", 
                "content": "## 💡 Key Takeaways\n\nKey insights will appear here when significant patterns are identified through our analysis.",
                "takeaways": ["Continue monitoring for emerging trends and patterns."],
                "source": "standard"
            }
                
        except Exception as e:
            logger.error(f"Key takeaways generation failed: {str(e)}")
            return {
                "title": "Key Takeaways",
                "content": "## 💡 Key Takeaways\n\nTakeaways are temporarily unavailable.",
                "fallback": True
            }
    
    async def _generate_enhanced_title(self, voiced_content: Dict, patterns: List[Dict], template: Dict) -> str:
        """Generate enhanced newsletter title"""
        try:
            if patterns:
                title_prompt = f"""Create an engaging newsletter title based on these key patterns:

PATTERNS: {[p.get('description', '') for p in patterns[:2]]}
TEMPLATE: {template['name']}

Make it compelling and reflective of the analytical depth."""

                title = await azure_clients.create_chat_completion(
                    client_type="gpt4",
                    messages=[
                        {"role": "system", "content": "Create sophisticated, engaging newsletter titles."},
                        {"role": "user", "content": title_prompt}
                    ],
                    model_deployment=self.model_deployment,
                    max_tokens=60,
                    temperature=0.7
                )
                
                return title.strip() if title else f"{template['name']} - {datetime.now().strftime('%B %d')}"
            
            return f"{template['name']} - {datetime.now().strftime('%B %d, %Y')}"
            
        except Exception as e:
            logger.warning(f"Enhanced title generation failed: {str(e)}")
            return f"{template['name']} - {datetime.now().strftime('%B %d, %Y')}"
    
    def _calculate_enhanced_metrics(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate enhanced newsletter metrics"""
        patterns = state.get("pattern_analyses", [])
        context = state.get("context_analyses", {})
        voiced = state.get("voiced_content", {})
        
        return {
            "total_articles": len(state.get("summaries", [])),
            "patterns_identified": len(patterns),
            "contexts_applied": len(context.get("articles", [])) + len(context.get("patterns", [])),
            "voice_applied": bool(voiced.get("summaries")),
            "analytical_score": min(10, len(patterns) * 2 + len(context.get("articles", [])) + len(context.get("patterns", []))),
            "enhancement_level": "high" if patterns else "medium" if context else "basic"
        }
    
    async def _generate_voice_intro(self, voiced_content: Dict) -> Dict[str, Any]:
        """Generate voice-driven introduction"""
        return {
            "title": "Welcome", 
            "content": "## 🎙️ Welcome to This Edition\n\nVoice-enhanced introduction coming soon."
        }
    
    async def _generate_featured_analysis(self, patterns: List[Dict], context: Dict) -> Dict[str, Any]:
        """Generate featured analysis section"""
        return {
            "title": "Featured Analysis", 
            "content": "## 🔬 Featured Analysis\n\nIn-depth analysis section with detailed insights."
        }
    
    async def _generate_story_connections(self, voiced_content: Dict, patterns: List[Dict]) -> Dict[str, Any]:
        """Generate story connections section"""
        return {
            "title": "Story Connections", 
            "content": "## 🔗 Story Connections\n\nCross-story analysis showing how different developments relate to each other."
        }
    
    async def _generate_voiced_briefs(self, voiced_content: Dict) -> Dict[str, Any]:
        """Generate voiced briefs section"""
        return {
            "title": "Voiced Briefs", 
            "content": "## 🗣️ Voiced Briefs\n\nVoice-applied quick updates and brief summaries."
        }
    
    async def _generate_closing_thoughts(self, patterns: List[Dict], voiced_content: Dict) -> Dict[str, Any]:
        """Generate closing thoughts section"""
        return {
            "title": "Closing Thoughts", 
            "content": "## 🤔 Closing Thoughts\n\nFinal insights and looking ahead to what's next."
        }
    
    async def _generate_executive_summary(self, patterns: List[Dict], context: Dict, voiced_content: Dict) -> Dict[str, Any]:
        """Generate executive summary section"""
        return {
            "title": "Executive Summary", 
            "content": "## 📋 Executive Summary\n\nComprehensive overview of this week's most important developments."
        }
    
    async def _generate_pattern_analysis_section(self, patterns: List[Dict]) -> Dict[str, Any]:
        """Generate pattern analysis section"""
        return {
            "title": "Pattern Analysis", 
            "content": "## 🧩 Pattern Analysis\n\nDetailed pattern breakdown showing connections and trends."
        }
    
    async def _generate_context_spotlight(self, context: Dict) -> Dict[str, Any]:
        """Generate context spotlight section"""
        return {
            "title": "Context Spotlight", 
            "content": "## 💡 Context Spotlight\n\nKey contextual insights that provide deeper understanding."
        }
    
    async def _generate_voiced_stories(self, voiced_content: Dict) -> Dict[str, Any]:
        """Generate voiced stories section"""
        return {
            "title": "Voiced Stories", 
            "content": "## 🎭 Voiced Stories\n\nVoice-enhanced article coverage with personality and perspective."
        }
    
    async def _generate_strategic_implications(self, patterns: List[Dict], context: Dict) -> Dict[str, Any]:
        """Generate strategic implications section"""
        return {
            "title": "Strategic Implications", 
            "content": "## 🎯 Strategic Implications\n\nForward-looking analysis of what these developments mean for the future."
        }
    
    async def _generate_generic_enhanced_section(self, section_name: str, voiced_content: Dict) -> Dict[str, Any]:
        """Generate generic enhanced section"""
        return {
            "title": section_name.replace('_', ' ').title(),
            "content": f"## {section_name.replace('_', ' ').title()}\n\nEnhanced {section_name} content with analytical depth.",
            "enhanced": True
        }
    
    def _create_enhanced_fallback_section(self, section_name: str) -> Dict[str, Any]:
        """Create fallback for enhanced sections"""
        return {
            "title": section_name.replace('_', ' ').title(),
            "content": f"## {section_name.replace('_', ' ').title()}\n\nEnhanced content temporarily unavailable.",
            "fallback": True
        }
    
    def _create_enhanced_fallback_sections(self, section_names: List[str]) -> Dict[str, Any]:
        """Create fallback for all enhanced sections"""
        return {name: self._create_enhanced_fallback_section(name) for name in section_names}

# Global enhanced newsletter composer instance
enhanced_newsletter_composer = EnhancedNewsletterComposer()