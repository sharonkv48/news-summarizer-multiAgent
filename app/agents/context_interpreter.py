import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import json

from ..core.clients import azure_clients
from ..core.config import settings
from ..utils.logger import logger

class ContextInterpreterAgent:
    """Adds historical, political, and cultural context to stories"""
    
    def __init__(self):
        self.model_deployment = settings.AZURE_GPT4_DEPLOYMENT
    
    async def add_context(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Add context to articles and patterns"""
        try:
            logger.info("📚 Context Interpreter: Adding context")
            
            summaries = state.get("summaries", [])
            pattern_analyses = state.get("pattern_analyses", [])
            
            if not summaries:
                logger.info("📊 No articles to add context to")
                state["context_analyses"] = []
                return state
            
            # Add context to individual articles
            article_contexts = await self._add_article_context(summaries)
            
            # Add context to patterns
            pattern_contexts = await self._add_pattern_context(pattern_analyses)
            
            # Update state
            state["context_analyses"] = {
                "articles": article_contexts,
                "patterns": pattern_contexts
            }
            
            logger.info(f"✅ Context Interpreter: Added context to {len(article_contexts)} articles and {len(pattern_contexts)} patterns")
            return state
            
        except Exception as e:
            logger.error(f"❌ Context Interpreter: Context addition failed: {str(e)}")
            state.setdefault("context_errors", []).append(f"Context addition failed: {str(e)}")
            state["context_analyses"] = {"articles": [], "patterns": []}
            return state
    
    async def _add_article_context(self, summaries: List[Dict]) -> List[Dict]:
        """Add context to individual articles"""
        try:
            contexts = []
            
            for summary in summaries[:5]:  # Limit to 5 articles for context
                if summary and summary.get("article_title") and summary.get("summary"):
                    context = await self._generate_article_context(summary)
                    if context:
                        contexts.append(context)
            
            return contexts
            
        except Exception as e:
            logger.error(f"Article context addition failed: {str(e)}")
            return []
    
    async def _generate_article_context(self, summary: Dict) -> Optional[Dict]:
        """Generate context for a single article"""
        try:
            context_prompt = f"""Add meaningful context to this news story:

TITLE: {summary['article_title']}
CONTENT: {summary['summary']}

Provide:
1. **Historical Context**: Has this happened before? Any relevant precedents?
2. **Significance**: Why does this story matter in the bigger picture?
3. **Broader Implications**: What could this lead to?
4. **Key Background**: What essential information helps understand this story?

Keep it concise but insightful (2-3 paragraphs max)."""

            context_text = await azure_clients.create_chat_completion(
                client_type="gpt4",
                messages=[
                    {
                        "role": "system",
                        "content": """You are a knowledgeable context analyst who adds historical and strategic context to news stories.
                        Focus on what readers need to know to fully understand the significance of each story."""
                    },
                    {
                        "role": "user",
                        "content": context_prompt
                    }
                ],
                model_deployment=self.model_deployment,
                max_tokens=400,
                temperature=0.3
            )
            
            if context_text:
                return {
                    "article_id": summary["article_id"],
                    "article_title": summary["article_title"],
                    "context": context_text.strip(),
                    "context_type": self._classify_context_type(context_text),
                    "depth": "medium"
                }
            return None
            
        except Exception as e:
            logger.warning(f"Context generation failed for {summary.get('article_id')}: {str(e)}")
            return None
    
    async def _add_pattern_context(self, pattern_analyses: List[Dict]) -> List[Dict]:
        """Add context to identified patterns"""
        try:
            contexts = []
            
            for pattern in pattern_analyses[:3]:  # Limit to 3 patterns
                context = await self._generate_pattern_context(pattern)
                if context:
                    contexts.append(context)
            
            return contexts
            
        except Exception as e:
            logger.error(f"Pattern context addition failed: {str(e)}")
            return []
    
    async def _generate_pattern_context(self, pattern: Dict) -> Optional[Dict]:
        """Generate context for a pattern"""
        try:
            context_prompt = f"""Add strategic context to this news pattern:

PATTERN: {pattern['description']}
TYPE: {pattern['type']}
SIGNIFICANCE: {pattern['significance']}

Explain:
1. **Why this pattern matters** in the broader context
2. **Historical parallels** or precedents
3. **Potential future developments**
4. **What readers should watch for next**

Provide 1-2 paragraphs of strategic insight."""

            context_text = await azure_clients.create_chat_completion(
                client_type="gpt4",
                messages=[
                    {
                        "role": "system",
                        "content": "You provide strategic context that helps readers understand the bigger implications of news patterns."
                    },
                    {
                        "role": "user",
                        "content": context_prompt
                    }
                ],
                model_deployment=self.model_deployment,
                max_tokens=300,
                temperature=0.3
            )
            
            if context_text:
                return {
                    "pattern_description": pattern["description"],
                    "pattern_type": pattern["type"],
                    "context": context_text.strip(),
                    "strategic_importance": self._assess_strategic_importance(context_text)
                }
            return None
            
        except Exception as e:
            logger.warning(f"Pattern context generation failed: {str(e)}")
            return None
    
    def _classify_context_type(self, context_text: str) -> str:
        """Classify the type of context"""
        text_lower = context_text.lower()
        
        if any(word in text_lower for word in ['historical', 'precedent', 'past', 'previously']):
            return "historical"
        elif any(word in text_lower for word in ['strategic', 'implication', 'consequence', 'impact']):
            return "strategic"
        elif any(word in text_lower for word in ['background', 'explanation', 'understanding']):
            return "explanatory"
        else:
            return "general"
    
    def _assess_strategic_importance(self, context_text: str) -> str:
        """Assess strategic importance of context"""
        text_lower = context_text.lower()
        
        if any(word in text_lower for word in ['critical', 'vital', 'essential', 'major implication']):
            return "high"
        elif any(word in text_lower for word in ['important', 'significant', 'notable']):
            return "medium"
        else:
            return "low"

# Global context interpreter instance
context_interpreter = ContextInterpreterAgent()