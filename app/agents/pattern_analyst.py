import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import json

from ..core.clients import azure_clients
from ..core.config import settings
from ..utils.logger import logger

class PatternAnalystAgent:
    """Identifies cross-story patterns, trends, and connections"""
    
    def __init__(self):
        self.model_deployment = settings.AZURE_GPT4_DEPLOYMENT
    
    async def analyze_patterns(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze patterns across all summaries"""
        try:
            logger.info("🔍 Pattern Analyst: Starting pattern analysis")
            
            summaries = state.get("summaries", [])
            bias_analyses = state.get("bias_analyses", [])
            
            if len(summaries) < 2:
                logger.info("📊 Not enough articles for pattern analysis")
                state["pattern_analyses"] = []
                return state
            
            # Analyze patterns
            patterns = await self._find_cross_story_patterns(summaries, bias_analyses)
            
            # Update state
            state["pattern_analyses"] = patterns
            state["pattern_metrics"] = {
                "total_patterns": len(patterns),
                "articles_analyzed": len(summaries),
                "pattern_types": list(set(p.get("type") for p in patterns))
            }
            
            logger.info(f"✅ Pattern Analyst: Found {len(patterns)} patterns across {len(summaries)} articles")
            return state
            
        except Exception as e:
            logger.error(f"❌ Pattern Analyst: Pattern analysis failed: {str(e)}")
            state.setdefault("pattern_analysis_errors", []).append(f"Pattern analysis failed: {str(e)}")
            state["pattern_analyses"] = []
            return state
    
    async def _find_cross_story_patterns(self, summaries: List[Dict], bias_analyses: List[Dict]) -> List[Dict]:
        """Find patterns and connections across multiple stories"""
        try:
            # Create analysis map
            analysis_map = {analysis["article_id"]: analysis for analysis in bias_analyses}
            
            # Prepare content for pattern analysis
            articles_data = []
            for summary in summaries:
                if summary and summary.get("article_title") and summary.get("summary"):
                    articles_data.append({
                        "title": summary["article_title"],
                        "summary": summary["summary"],
                        "bias": analysis_map.get(summary["article_id"], {}),
                        "article_id": summary["article_id"]
                    })
            
            if len(articles_data) < 2:
                return []
            
            # Generate pattern analysis
            patterns = await self._generate_pattern_analysis(articles_data)
            return patterns
            
        except Exception as e:
            logger.error(f"Pattern finding failed: {str(e)}")
            return []
    
    async def _generate_pattern_analysis(self, articles_data: List[Dict]) -> List[Dict]:
        """Generate pattern analysis using AI"""
        try:
            # Prepare articles context
            articles_context = "\n\n".join([
                f"ARTICLE {i+1}:\nTitle: {article['title']}\nSummary: {article['summary']}\n"
                f"Bias: {article['bias'].get('political_leaning', 'unknown')}"
                for i, article in enumerate(articles_data[:8])  # Limit to 8 articles for context
            ])
            
            pattern_prompt = f"""Analyze these news articles and identify cross-story patterns, trends, and connections:

{articles_context}

Look for:
1. **Emerging Trends**: What patterns are appearing across multiple stories?
2. **Contradictions**: Where do stories conflict or show different perspectives?
3. **Consensus Areas**: What points do most stories agree on?
4. **Narrative Threads**: What underlying themes connect these stories?
5. **Significance**: Which patterns matter most for understanding the bigger picture?

Provide 3-5 key pattern insights with specific examples from the articles."""

            analysis_text = await azure_clients.create_chat_completion(
                client_type="gpt4",
                messages=[
                    {
                        "role": "system", 
                        "content": """You are a expert news analyst who identifies patterns and connections across multiple stories.
                        Focus on meaningful insights that help readers understand the bigger picture."""
                    },
                    {
                        "role": "user", 
                        "content": pattern_prompt
                    }
                ],
                model_deployment=self.model_deployment,
                max_tokens=800,
                temperature=0.3
            )
            
            if analysis_text:
                return self._parse_pattern_analysis(analysis_text, articles_data)
            return []
            
        except Exception as e:
            logger.error(f"Pattern generation failed: {str(e)}")
            return []
    
    def _parse_pattern_analysis(self, analysis_text: str, articles_data: List[Dict]) -> List[Dict]:
        """Parse AI response into structured pattern data"""
        try:
            # Simple parsing - in practice you'd want more sophisticated parsing
            patterns = []
            lines = analysis_text.split('\n')
            
            current_pattern = None
            for line in lines:
                line = line.strip()
                if line.startswith(('1.', '2.', '3.', '4.', '5.', '-', '•')) and len(line) > 20:
                    pattern_text = line.lstrip('12345.-• ').strip()
                    if pattern_text:
                        patterns.append({
                            "type": self._classify_pattern_type(pattern_text),
                            "description": pattern_text,
                            "confidence": "high",
                            "articles_count": len(articles_data),
                            "significance": self._assess_significance(pattern_text)
                        })
            
            # Ensure we have at least some patterns
            if not patterns and analysis_text:
                patterns.append({
                    "type": "trend",
                    "description": analysis_text[:200] + "...",
                    "confidence": "medium", 
                    "articles_count": len(articles_data),
                    "significance": "medium"
                })
            
            return patterns[:5]  # Limit to 5 patterns
            
        except Exception as e:
            logger.warning(f"Pattern parsing failed: {str(e)}")
            return []
    
    def _classify_pattern_type(self, pattern_text: str) -> str:
        """Classify the type of pattern"""
        text_lower = pattern_text.lower()
        
        if any(word in text_lower for word in ['trend', 'emerging', 'growing', 'increase']):
            return "emerging_trend"
        elif any(word in text_lower for word in ['conflict', 'disagreement', 'contradict', 'opposing']):
            return "contradiction"
        elif any(word in text_lower for word in ['agree', 'consensus', 'unified', 'shared']):
            return "consensus"
        elif any(word in text_lower for word in ['theme', 'narrative', 'storyline', 'thread']):
            return "narrative"
        else:
            return "insight"
    
    def _assess_significance(self, pattern_text: str) -> str:
        """Assess significance of pattern"""
        text_lower = pattern_text.lower()
        
        high_impact_words = ['major', 'significant', 'critical', 'important', 'substantial']
        medium_impact_words = ['notable', 'interesting', 'developing', 'emerging']
        
        if any(word in text_lower for word in high_impact_words):
            return "high"
        elif any(word in text_lower for word in medium_impact_words):
            return "medium"
        else:
            return "low"

# Global pattern analyst instance
pattern_analyst = PatternAnalystAgent()