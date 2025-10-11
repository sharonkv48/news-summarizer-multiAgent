import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import json

from ..core.clients import azure_clients
from ..core.config import settings
from ..utils.logger import logger

class VoiceAgent:
    """Applies consistent editorial voice, tone, and style"""
    
    def __init__(self):
        self.model_deployment = settings.AZURE_GPT4_DEPLOYMENT
        self.voice_profiles = {
            "informed_analyst": {
                "description": "Professional, analytical, balanced",
                "traits": ["objective", "insightful", "authoritative", "measured"],
                "style_guide": "Focus on facts and analysis. Avoid sensationalism. Provide balanced perspectives."
            },
            "witty_observer": {
                "description": "Smart, slightly irreverent, engaging", 
                "traits": ["clever", "engaging", "observant", "humorous"],
                "style_guide": "Use wit sparingly. Be clever but not snarky. Engage readers with personality."
            },
            "skeptical_investigator": {
                "description": "Questioning, thorough, evidence-based",
                "traits": ["questioning", "thorough", "evidence-focused", "cautious"],
                "style_guide": "Ask probing questions. Highlight uncertainties. Follow the evidence."
            },
            "concise_reporter": {
                "description": "Direct, clear, to-the-point",
                "traits": ["concise", "clear", "direct", "efficient"],
                "style_guide": "Get to the point quickly. Use simple language. Avoid fluff."
            }
        }
    
    async def apply_voice(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Apply editorial voice to all content"""
        try:
            logger.info("🎭 Voice Agent: Applying editorial voice")
            
            voice_profile = state.get("user_preferences", {}).get("voice_profile", "informed_analyst")
            summaries = state.get("summaries", [])
            pattern_analyses = state.get("pattern_analyses", [])
            context_analyses = state.get("context_analyses", {})
            
            # Apply voice to summaries
            voiced_summaries = await self._voice_summaries(summaries, voice_profile)
            
            # Apply voice to patterns
            voiced_patterns = await self._voice_patterns(pattern_analyses, voice_profile)
            
            # Apply voice to context
            voiced_context = await self._voice_context(context_analyses, voice_profile)
            
            # Update state
            state["voiced_content"] = {
                "summaries": voiced_summaries,
                "patterns": voiced_patterns,
                "context": voiced_context,
                "voice_profile": voice_profile,
                "voice_applied_at": datetime.now().isoformat()
            }
            
            logger.info(f"✅ Voice Agent: Applied '{voice_profile}' voice to all content")
            return state
            
        except Exception as e:
            logger.error(f"❌ Voice Agent: Voice application failed: {str(e)}")
            state.setdefault("voice_errors", []).append(f"Voice application failed: {str(e)}")
            state["voiced_content"] = {}
            return state
    
    async def _voice_summaries(self, summaries: List[Dict], voice_profile: str) -> List[Dict]:
        """Apply voice to article summaries"""
        try:
            voiced_summaries = []
            
            for summary in summaries[:5]:  # Limit to 5 summaries for voice application
                if summary and summary.get("summary"):
                    voiced_summary = await self._apply_voice_to_text(
                        summary["summary"], 
                        f"news summary about: {summary.get('article_title', '')}",
                        voice_profile
                    )
                    if voiced_summary:
                        voiced_summaries.append({
                            **summary,
                            "voiced_summary": voiced_summary,
                            "original_summary": summary["summary"]  # Keep original for reference
                        })
                    else:
                        voiced_summaries.append(summary)  # Keep original if voice fails
            
            return voiced_summaries
            
        except Exception as e:
            logger.error(f"Summary voicing failed: {str(e)}")
            return summaries  # Return originals on failure
    
    async def _voice_patterns(self, patterns: List[Dict], voice_profile: str) -> List[Dict]:
        """Apply voice to pattern analyses"""
        try:
            voiced_patterns = []
            
            for pattern in patterns:
                if pattern and pattern.get("description"):
                    voiced_description = await self._apply_voice_to_text(
                        pattern["description"],
                        f"news pattern analysis of type: {pattern.get('type', '')}",
                        voice_profile
                    )
                    if voiced_description:
                        voiced_patterns.append({
                            **pattern,
                            "voiced_description": voiced_description,
                            "original_description": pattern["description"]
                        })
                    else:
                        voiced_patterns.append(pattern)
            
            return voiced_patterns
            
        except Exception as e:
            logger.error(f"Pattern voicing failed: {str(e)}")
            return patterns
    
    async def _voice_context(self, context_analyses: Dict, voice_profile: str) -> Dict:
        """Apply voice to context analyses"""
        try:
            voiced_context = {"articles": [], "patterns": []}
            
            # Voice article contexts
            for context in context_analyses.get("articles", []):
                if context and context.get("context"):
                    voiced_text = await self._apply_voice_to_text(
                        context["context"],
                        f"context analysis for: {context.get('article_title', '')}",
                        voice_profile
                    )
                    if voiced_text:
                        voiced_context["articles"].append({
                            **context,
                            "voiced_context": voiced_text,
                            "original_context": context["context"]
                        })
                    else:
                        voiced_context["articles"].append(context)
            
            # Voice pattern contexts
            for context in context_analyses.get("patterns", []):
                if context and context.get("context"):
                    voiced_text = await self._apply_voice_to_text(
                        context["context"],
                        f"pattern context analysis",
                        voice_profile
                    )
                    if voiced_text:
                        voiced_context["patterns"].append({
                            **context,
                            "voiced_context": voiced_text,
                            "original_context": context["context"]
                        })
                    else:
                        voiced_context["patterns"].append(context)
            
            return voiced_context
            
        except Exception as e:
            logger.error(f"Context voicing failed: {str(e)}")
            return context_analyses
    
    async def _apply_voice_to_text(self, text: str, content_type: str, voice_profile: str) -> Optional[str]:
        """Apply specific voice profile to text"""
        try:
            voice_config = self.voice_profiles.get(voice_profile, self.voice_profiles["informed_analyst"])
            
            voice_prompt = f"""Rewrite the following {content_type} using this editorial voice:

VOICE PROFILE: {voice_profile}
TRAITS: {', '.join(voice_config['traits'])}
STYLE GUIDE: {voice_config['style_guide']}

CONTENT TO REWRITE:
{text}

Please maintain all factual accuracy while applying the specified voice and style."""

            voiced_text = await azure_clients.create_chat_completion(
                client_type="gpt4",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a skilled editor who can adapt writing to different voice profiles while preserving factual accuracy."
                    },
                    {
                        "role": "user", 
                        "content": voice_prompt
                    }
                ],
                model_deployment=self.model_deployment,
                max_tokens=len(text) + 100,  # Slightly more tokens for voice adaptation
                temperature=0.7  # Higher temperature for creative voice application
            )
            
            return voiced_text.strip() if voiced_text else None
            
        except Exception as e:
            logger.warning(f"Voice application failed: {str(e)}")
            return None
    
    def get_available_voices(self) -> Dict[str, Any]:
        """Get available voice profiles"""
        return self.voice_profiles

# Global voice agent instance
voice_agent = VoiceAgent()