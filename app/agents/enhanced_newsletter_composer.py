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
            }
        }
    
    async def create_enhanced_newsletter(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Create newsletter with progressive disclosure"""
        try:
            logger.info("🎨 Enhanced Newsletter Composer: Creating progressive newsletter")
            
            # Get all content
            voiced_content = state.get("voiced_content", {})
            pattern_analyses = state.get("pattern_analyses", [])
            context_analyses = state.get("context_analyses", {})
            
            # Get basic newsletter first
            from .newsletter_composer import newsletter_composer
            basic_state = await newsletter_composer.create_newsletter(state)
            basic_newsletter = basic_state.get("newsletter_content", {})
            
            # Generate enhanced section (SIMPLE CONTENT ONLY)
            enhanced_section = await self._generate_enhanced_analysis_sections(
                voiced_content, pattern_analyses, context_analyses
            )
            
            # ✅ FIX: Create clean newsletter structure
            newsletter_content = {
                "template": "progressive",
                "title": await self._generate_enhanced_title(voiced_content, pattern_analyses, {"name": "Enhanced Digest"}),
                "generated_at": datetime.now().isoformat(),
                "sections": {
                    # Keep all basic sections (they should already be clean)
                    **basic_newsletter.get("sections", {}),
                    # Add enhanced analysis as simple content
                    "enhanced_analysis": enhanced_section
                },
                # ✅ FIX: Simplify enhancements metadata
                "enhancements": {
                    "patterns_count": len(pattern_analyses),
                    "context_count": len(context_analyses.get('articles', [])) + len(context_analyses.get('patterns', [])),
                    "voice_profile": voiced_content.get("voice_profile", "none"),
                    "progressive": True
                },
                "metadata": self._calculate_enhanced_metrics(state)
            }
            
            # Clean the newsletter data before returning
            newsletter_content = self._clean_newsletter_data(newsletter_content)
            
            state["enhanced_newsletter_content"] = newsletter_content
            
            logger.info("✅ Enhanced Newsletter Composer: Created progressive newsletter")
            return state
            
        except Exception as e:
            logger.error(f"❌ Progressive newsletter creation failed: {str(e)}")
            # Fall back to basic newsletter
            from .newsletter_composer import newsletter_composer
            return await newsletter_composer.create_newsletter(state)
    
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
    
    async def _generate_enhanced_stories(self, voiced_content: Dict, context: Dict) -> Dict[str, Any]:
        """Generate enhanced stories with voice and context"""
        try:
            voiced_summaries = voiced_content.get('summaries', [])
            context_map = {ctx['article_id']: ctx for ctx in context.get('articles', [])}
            
            enhanced_stories = []
            for summary in voiced_summaries[:4]:
                story_context = context_map.get(summary.get('article_id'))
                
                story_content = f"### {summary.get('article_title', 'Story')}\n\n"
                story_content += f"{summary.get('voiced_summary', summary.get('summary', 'Summary not available.'))}\n\n"
                
                if story_context and story_context.get('context'):
                    story_content += f"**📖 Context**: {story_context['context']}\n\n"
                
                enhanced_stories.append({
                    "headline": summary.get('article_title', ''),
                    "content": story_content,
                    "summary": summary.get('voiced_summary', summary.get('summary', '')),
                    "context": story_context.get('context') if story_context else None,
                    "has_voice": 'voiced_summary' in summary,
                    "has_context": story_context is not None
                })
            
            # Create combined content
            stories_content = "## 📰 Enhanced Story Coverage\n\n"
            for story in enhanced_stories:
                stories_content += story['content']
            
            return {
                "title": "Enhanced Stories",
                "content": stories_content,
                "stories": enhanced_stories,
                "voice_applied": any(s['has_voice'] for s in enhanced_stories),
                "context_included": any(s['has_context'] for s in enhanced_stories),
                "total_stories": len(enhanced_stories)
            }
                
        except Exception as e:
            logger.error(f"Enhanced stories generation failed: {str(e)}")
            return {
                "title": "Enhanced Stories",
                "content": "## 📰 Story Coverage\n\nStory content is temporarily unavailable.",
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