# Moderately smart orchestrator
import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import json

from ..core.clients import azure_clients
from ..core.config import settings
from ..services.cache import cache_manager
from ..services.validation import ValidationService
from ..utils.logger import logger

class OrchestratorAgent:
    """Moderately smart orchestrator that coordinates the multi-agent workflow"""
    
    def __init__(self):
        self.validation_service = ValidationService()
        self.retry_counts: Dict[str, int] = {}
        self.max_retries = settings.MAX_RETRY_ATTEMPTS
    
    async def initialize_workflow(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Initialize and validate the workflow state"""
        try:
            logger.info("[TARGET] Orchestrator: Initializing workflow")
            
            # [OK] FIX: Ensure all list fields are initialized
            list_fields = [
                'raw_articles', 'collection_errors', 'processed_articles', 
                'processing_errors', 'summaries', 'summarization_errors',
                'bias_analyses', 'bias_analysis_errors', 'clusters', 
                'synthesis_errors', 'output_errors', 'completed_steps',
                'orchestrator_decisions', 'pattern_analyses', 'pattern_analysis_errors',
                'context_errors', 'voice_errors'
            ]
            
            for field in list_fields:
                if field not in state or state[field] is None:
                    state[field] = []
                    logger.debug(f"[PROCESS] Initialized {field} to empty list")
            
            # Initialize dict fields
            dict_fields = ['retry_count', 'validation_passed', 'quality_scores', 'context_analyses', 'voiced_content']
            for field in dict_fields:
                if field not in state or state[field] is None:
                    state[field] = {}
                    logger.debug(f"[PROCESS] Initialized {field} to empty dict")
            
            # Validate input parameters
            validation_result = await self.validation_service.validate_input(state)
            if not validation_result["valid"]:
                raise ValueError(f"Input validation failed: {validation_result['errors']}")
            
            # Initialize state metadata
            state.update({
                "current_step": "initialize",
                "workflow_started_at": datetime.now().isoformat()
            })
            
            logger.info("[OK] Orchestrator: Workflow initialized successfully")
            return state
            
        except Exception as e:
            logger.error(f"[ERROR] Orchestrator: Workflow initialization failed: {str(e)}")
            raise
    
    async def route_to_collector(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Route to news collector with validation"""
        try:
            logger.info("[RETRY] Orchestrator: Routing to News Collector")
            
            # Record decision
            decision = {
                "step": "route_to_collector",
                "timestamp": datetime.now().isoformat(),
                "decision": "proceed_with_collection",
                "reason": "Input validation passed, proceeding with news collection"
            }
            state["orchestrator_decisions"].append(decision)
            
            # Validate we have necessary parameters
            if not state.get("categories") or not state.get("max_articles"):
                raise ValueError("Missing required parameters for news collection")
            
            state["current_step"] = "news_collection"
            state["validation_passed"]["pre_collection"] = True
            
            logger.info("[OK] Orchestrator: Successfully routed to News Collector")
            return state
            
        except Exception as e:
            logger.error(f"[ERROR] Orchestrator: Failed to route to collector: {str(e)}")
            state.setdefault("collection_errors", []).append(f"Orchestrator routing error: {str(e)}")
            raise
    
    async def validate_collection_results(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Validate news collection results and decide next steps"""
        try:
            logger.info("[VALIDATE] Orchestrator: Validating collection results")
            
            raw_articles = state.get("raw_articles", [])
            collection_errors = state.get("collection_errors", [])
            
            # Check if collection was successful
            if collection_errors and len(raw_articles) == 0:
                decision = {
                    "step": "validate_collection",
                    "timestamp": datetime.now().isoformat(),
                    "decision": "retry_collection",
                    "reason": "Collection failed with errors and no articles retrieved"
                }
                
                retry_count = state["retry_count"].get("collection", 0)
                if retry_count < self.max_retries:
                    state["retry_count"]["collection"] = retry_count + 1
                    state["current_step"] = "news_collection"  # Retry collection
                    decision["decision"] = "retry_collection"
                    decision["reason"] = f"Retry attempt {retry_count + 1}"
                else:
                    decision["decision"] = "abort_workflow"
                    decision["reason"] = "Max retries exceeded for collection"
                    raise ValueError("News collection failed after maximum retries")
                    
                state["orchestrator_decisions"].append(decision)
                return state
            
            # Validate article quality and quantity
            validation_result = await self.validation_service.validate_articles(raw_articles)
            
            if not validation_result["valid"]:
                logger.warning(f"Article validation issues: {validation_result['warnings']}")
            
            decision = {
                "step": "validate_collection",
                "timestamp": datetime.now().isoformat(),
                "decision": "proceed_to_processing",
                "reason": f"Collection successful: {len(raw_articles)} articles, {len(collection_errors)} errors",
                "validation_result": validation_result
            }
            
            state["orchestrator_decisions"].append(decision)
            state["validation_passed"]["collection"] = True
            state["quality_scores"]["collection"] = validation_result.get("quality_score", 0.8)
            state["current_step"] = "article_processing"
            
            logger.info(f"[OK] Orchestrator: Collection validated - {len(raw_articles)} articles")
            return state
            
        except Exception as e:
            logger.error(f"[ERROR] Orchestrator: Collection validation failed: {str(e)}")
            state.setdefault("processing_errors", []).append(f"Collection validation error: {str(e)}")
            raise
    
    async def route_to_summarizer(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Route articles to summarizer with optimization decisions"""
        try:
            logger.info("[RETRY] Orchestrator: Routing to Summarizer")
            
            processed_articles = state.get("processed_articles", [])
            
            if not processed_articles:
                raise ValueError("No processed articles available for summarization")
            
            # Make strategic decisions about summarization
            summarization_strategy = await self._determine_summarization_strategy(processed_articles)
            
            decision = {
                "step": "route_to_summarizer",
                "timestamp": datetime.now().isoformat(),
                "decision": "proceed_with_summarization",
                "strategy": summarization_strategy,
                "article_count": len(processed_articles),
                "reason": f"Using {summarization_strategy} strategy for {len(processed_articles)} articles"
            }
            
            state["orchestrator_decisions"].append(decision)
            state["summarization_strategy"] = summarization_strategy
            state["current_step"] = "summarization"
            state["validation_passed"]["pre_summarization"] = True
            
            logger.info(f"[OK] Orchestrator: Routing {len(processed_articles)} articles to summarizer")
            return state
            
        except Exception as e:
            logger.error(f"[ERROR] Orchestrator: Failed to route to summarizer: {str(e)}")
            state.setdefault("summarization_errors", []).append(f"Orchestrator routing error: {str(e)}")
            raise
    
    async def validate_summarization_results(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Validate summarization results and handle failures"""
        try:
            logger.info("[VALIDATE] Orchestrator: Validating summarization results")
            
            summaries = state.get("summaries", [])
            summarization_errors = state.get("summarization_errors", [])
            
            # Check summarization success rate
            success_rate = len(summaries) / len(state.get("processed_articles", [])) if state.get("processed_articles") else 0
            
            if success_rate < 0.5:  # If less than 50% success
                retry_count = state["retry_count"].get("summarization", 0)
                
                if retry_count < self.max_retries:
                    decision = {
                        "step": "validate_summarization",
                        "timestamp": datetime.now().isoformat(),
                        "decision": "retry_summarization",
                        "reason": f"Low success rate ({success_rate:.2f}), retry attempt {retry_count + 1}",
                        "success_rate": success_rate
                    }
                    
                    state["retry_count"]["summarization"] = retry_count + 1
                    state["current_step"] = "summarization"
                else:
                    decision = {
                        "step": "validate_summarization",
                        "timestamp": datetime.now().isoformat(),
                        "decision": "continue_with_partial",
                        "reason": f"Max retries exceeded, continuing with {len(summaries)} summaries",
                        "success_rate": success_rate
                    }
                    state["current_step"] = "bias_analysis"
                    
            else:
                decision = {
                    "step": "validate_summarization",
                    "timestamp": datetime.now().isoformat(),
                    "decision": "proceed_to_bias_analysis",
                    "reason": f"Summarization successful: {len(summaries)} summaries generated",
                    "success_rate": success_rate
                }
                state["current_step"] = "bias_analysis"
            
            state["orchestrator_decisions"].append(decision)
            state["validation_passed"]["summarization"] = success_rate >= 0.3  # Minimum threshold
            state["quality_scores"]["summarization"] = success_rate
            
            logger.info(f"[OK] Orchestrator: Summarization validated - {len(summaries)} summaries")
            return state
            
        except Exception as e:
            logger.error(f"[ERROR] Orchestrator: Summarization validation failed: {str(e)}")
            state.setdefault("bias_analysis_errors", []).append(f"Summarization validation error: {str(e)}")
            raise
    
    async def route_to_bias_analyst(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Route to bias analyst with better prioritization"""
        try:
            logger.info("[RETRY] Orchestrator: Routing to Bias Analyst")
            
            summaries = state.get("summaries", [])
            
            # [OK] FIX: Filter invalid summaries
            valid_summaries = [s for s in summaries if s is not None and isinstance(s, dict)]
            
            if not valid_summaries:
                logger.warning("No valid summaries available for bias analysis")
                state["current_step"] = "pattern_analysis"  # Skip to pattern analysis
                return state
            
            # [OK] FIX: Use enhanced prioritization logic
            prioritization_result = await self._prioritize_bias_analysis(valid_summaries)
            
            decision = {
                "step": "route_to_bias_analyst",
                "timestamp": datetime.now().isoformat(),
                "decision": "proceed_with_bias_analysis",
                "prioritization": prioritization_result,
                "articles_to_analyze": len(prioritization_result.get("high_priority", [])),
                "reason": f"Prioritized {len(prioritization_result.get('high_priority', []))} articles for deep analysis"
            }
            
            state["orchestrator_decisions"].append(decision)
            state["bias_analysis_priority"] = prioritization_result
            state["current_step"] = "bias_analysis"
            state["validation_passed"]["pre_bias_analysis"] = True
            
            logger.info(f"[OK] Orchestrator: Routing {len(valid_summaries)} summaries to Bias Analyst")
            return state
            
        except Exception as e:
            logger.error(f"[ERROR] Orchestrator: Failed to route to bias analyst: {str(e)}")
            state.setdefault("bias_analysis_errors", []).append(f"Orchestrator routing error: {str(e)}")
            # Don't fail the workflow, just skip bias analysis
            state["current_step"] = "pattern_analysis"
            return state
    
    async def validate_bias_analysis_results(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Validate bias analysis results"""
        try:
            logger.info("[VALIDATE] Orchestrator: Validating bias analysis results")
            
            bias_analyses = state.get("bias_analyses", [])
            bias_errors = state.get("bias_analysis_errors", [])
            
            # Basic validation of bias analysis results
            validation_result = await self.validation_service.validate_bias_analyses(bias_analyses)
            
            decision = {
                "step": "validate_bias_analysis",
                "timestamp": datetime.now().isoformat(),
                "decision": "proceed_to_pattern_analysis",
                "reason": f"Bias analysis completed: {len(bias_analyses)} analyses, {len(bias_errors)} errors",
                "validation_result": validation_result
            }
            
            state["orchestrator_decisions"].append(decision)
            state["validation_passed"]["bias_analysis"] = validation_result["valid"]
            state["quality_scores"]["bias_analysis"] = validation_result.get("quality_score", 0.8)
            state["current_step"] = "pattern_analysis"
            
            logger.info(f"[OK] Orchestrator: Bias analysis validated - {len(bias_analyses)} analyses")
            return state
            
        except Exception as e:
            logger.error(f"[ERROR] Orchestrator: Bias analysis validation failed: {str(e)}")
            state.setdefault("pattern_analysis_errors", []).append(f"Bias analysis validation error: {str(e)}")
            state["current_step"] = "pattern_analysis"  # Continue to pattern analysis
            return state

    async def route_to_pattern_analyst(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Route to pattern analyst with validation"""
        try:
            logger.info("🔄 Orchestrator: Routing to Pattern Analyst")
            
            summaries = state.get("summaries", [])
            
            if len(summaries) < 2:
                decision = {
                    "step": "route_to_pattern_analyst",
                    "timestamp": datetime.now().isoformat(),
                    "decision": "skip_pattern_analysis",
                    "reason": f"Only {len(summaries)} summaries available - insufficient for pattern analysis"
                }
                state["orchestrator_decisions"].append(decision)
                state["current_step"] = "context_interpretation"  # Skip to next
                return state
            
            decision = {
                "step": "route_to_pattern_analyst",
                "timestamp": datetime.now().isoformat(),
                "decision": "proceed_with_pattern_analysis",
                "reason": f"Proceeding with pattern analysis for {len(summaries)} summaries",
                "summary_count": len(summaries)
            }
            
            state["orchestrator_decisions"].append(decision)
            state["current_step"] = "pattern_analysis"
            state["validation_passed"]["pre_pattern_analysis"] = True
            
            logger.info("✅ Orchestrator: Successfully routed to Pattern Analyst")
            return state
            
        except Exception as e:
            logger.error(f"❌ Orchestrator: Failed to route to pattern analyst: {str(e)}")
            state.setdefault("pattern_analysis_errors", []).append(f"Orchestrator routing error: {str(e)}")
            state["current_step"] = "context_interpretation"  # Continue to next
            return state

    async def validate_pattern_analysis_results(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Validate pattern analysis results"""
        try:
            logger.info("🔍 Orchestrator: Validating pattern analysis results")
            
            pattern_analyses = state.get("pattern_analyses", [])
            pattern_errors = state.get("pattern_analysis_errors", [])
            
            decision = {
                "step": "validate_pattern_analysis",
                "timestamp": datetime.now().isoformat(),
                "decision": "proceed_to_context_interpretation",
                "reason": f"Pattern analysis completed: {len(pattern_analyses)} patterns, {len(pattern_errors)} errors",
                "patterns_found": len(pattern_analyses)
            }
            
            state["orchestrator_decisions"].append(decision)
            state["validation_passed"]["pattern_analysis"] = len(pattern_errors) == 0
            state["quality_scores"]["pattern_analysis"] = len(pattern_analyses) / max(len(state.get("summaries", [])), 1)
            state["current_step"] = "context_interpretation"
            
            logger.info(f"✅ Orchestrator: Pattern analysis validated - {len(pattern_analyses)} patterns")
            return state
            
        except Exception as e:
            logger.error(f"❌ Orchestrator: Pattern analysis validation failed: {str(e)}")
            state.setdefault("context_errors", []).append(f"Pattern analysis validation error: {str(e)}")
            state["current_step"] = "context_interpretation"  # Continue anyway
            return state

    async def route_to_context_interpreter(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Route to context interpreter"""
        try:
            logger.info("🔄 Orchestrator: Routing to Context Interpreter")
            
            summaries = state.get("summaries", [])
            pattern_analyses = state.get("pattern_analyses", [])
            
            if not summaries:
                decision = {
                    "step": "route_to_context_interpreter",
                    "timestamp": datetime.now().isoformat(),
                    "decision": "skip_context_interpretation",
                    "reason": "No summaries available for context interpretation"
                }
                state["orchestrator_decisions"].append(decision)
                state["current_step"] = "voice_application"  # Skip to next
                return state
            
            decision = {
                "step": "route_to_context_interpreter",
                "timestamp": datetime.now().isoformat(),
                "decision": "proceed_with_context_interpretation",
                "reason": f"Proceeding with context interpretation for {len(summaries)} summaries and {len(pattern_analyses)} patterns",
                "content_available": len(summaries) + len(pattern_analyses)
            }
            
            state["orchestrator_decisions"].append(decision)
            state["current_step"] = "context_interpretation"
            state["validation_passed"]["pre_context_interpretation"] = True
            
            logger.info("✅ Orchestrator: Successfully routed to Context Interpreter")
            return state
            
        except Exception as e:
            logger.error(f"❌ Orchestrator: Failed to route to context interpreter: {str(e)}")
            state.setdefault("context_errors", []).append(f"Orchestrator routing error: {str(e)}")
            state["current_step"] = "voice_application"  # Continue to next
            return state

    async def validate_context_interpretation_results(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Validate context interpretation results"""
        try:
            logger.info("🔍 Orchestrator: Validating context interpretation results")
            
            context_analyses = state.get("context_analyses", {})
            context_errors = state.get("context_errors", [])
            
            article_contexts = len(context_analyses.get("articles", []))
            pattern_contexts = len(context_analyses.get("patterns", []))
            
            decision = {
                "step": "validate_context_interpretation",
                "timestamp": datetime.now().isoformat(),
                "decision": "proceed_to_voice_application",
                "reason": f"Context interpretation completed: {article_contexts} article contexts, {pattern_contexts} pattern contexts, {len(context_errors)} errors",
                "contexts_generated": article_contexts + pattern_contexts
            }
            
            state["orchestrator_decisions"].append(decision)
            state["validation_passed"]["context_interpretation"] = len(context_errors) == 0
            state["quality_scores"]["context_interpretation"] = (article_contexts + pattern_contexts) / max(len(state.get("summaries", [])) + len(state.get("pattern_analyses", [])), 1)
            state["current_step"] = "voice_application"
            
            logger.info(f"✅ Orchestrator: Context interpretation validated - {article_contexts + pattern_contexts} contexts")
            return state
            
        except Exception as e:
            logger.error(f"❌ Orchestrator: Context interpretation validation failed: {str(e)}")
            state.setdefault("voice_errors", []).append(f"Context interpretation validation error: {str(e)}")
            state["current_step"] = "voice_application"  # Continue anyway
            return state

    async def route_to_voice_agent(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Route to voice agent"""
        try:
            logger.info("🔄 Orchestrator: Routing to Voice Agent")
            
            summaries = state.get("summaries", [])
            pattern_analyses = state.get("pattern_analyses", [])
            context_analyses = state.get("context_analyses", {})
            
            # Check if we have content to voice
            has_content = len(summaries) > 0 or len(pattern_analyses) > 0 or len(context_analyses.get("articles", [])) > 0
            
            if not has_content:
                decision = {
                    "step": "route_to_voice_agent",
                    "timestamp": datetime.now().isoformat(),
                    "decision": "skip_voice_application",
                    "reason": "No content available for voice application"
                }
                state["orchestrator_decisions"].append(decision)
                state["current_step"] = "enhanced_synthesis"  # Skip to next
                return state
            
            voice_profile = state.get("user_preferences", {}).get("voice_profile", "informed_analyst")
            
            decision = {
                "step": "route_to_voice_agent",
                "timestamp": datetime.now().isoformat(),
                "decision": "proceed_with_voice_application",
                "reason": f"Proceeding with voice application using '{voice_profile}' profile",
                "voice_profile": voice_profile,
                "content_available": len(summaries) + len(pattern_analyses) + len(context_analyses.get("articles", []))
            }
            
            state["orchestrator_decisions"].append(decision)
            state["current_step"] = "voice_application"
            state["validation_passed"]["pre_voice_application"] = True
            
            logger.info(f"✅ Orchestrator: Successfully routed to Voice Agent (profile: {voice_profile})")
            return state
            
        except Exception as e:
            logger.error(f"❌ Orchestrator: Failed to route to voice agent: {str(e)}")
            state.setdefault("voice_errors", []).append(f"Orchestrator routing error: {str(e)}")
            state["current_step"] = "enhanced_synthesis"  # Continue to next
            return state

    async def validate_voice_application_results(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Validate voice application results"""
        try:
            logger.info("🔍 Orchestrator: Validating voice application results")
            
            voiced_content = state.get("voiced_content", {})
            voice_errors = state.get("voice_errors", [])
            
            voiced_summaries = len(voiced_content.get("summaries", []))
            voiced_patterns = len(voiced_content.get("patterns", []))
            voiced_contexts = len(voiced_content.get("context", {}).get("articles", [])) + len(voiced_content.get("context", {}).get("patterns", []))
            
            decision = {
                "step": "validate_voice_application",
                "timestamp": datetime.now().isoformat(),
                "decision": "proceed_to_enhanced_synthesis",
                "reason": f"Voice application completed: {voiced_summaries} voiced summaries, {voiced_patterns} voiced patterns, {voiced_contexts} voiced contexts, {len(voice_errors)} errors",
                "voice_profile": voiced_content.get("voice_profile", "none"),
                "content_voiced": voiced_summaries + voiced_patterns + voiced_contexts
            }
            
            state["orchestrator_decisions"].append(decision)
            state["validation_passed"]["voice_application"] = len(voice_errors) == 0
            state["quality_scores"]["voice_application"] = (voiced_summaries + voiced_patterns + voiced_contexts) / max(len(state.get("summaries", [])) + len(state.get("pattern_analyses", [])) + len(state.get("context_analyses", {}).get("articles", [])), 1)
            state["current_step"] = "enhanced_synthesis"
            
            logger.info(f"✅ Orchestrator: Voice application validated - {voiced_summaries + voiced_patterns + voiced_contexts} items voiced")
            return state
            
        except Exception as e:
            logger.error(f"❌ Orchestrator: Voice application validation failed: {str(e)}")
            state.setdefault("synthesis_errors", []).append(f"Voice application validation error: {str(e)}")
            state["current_step"] = "enhanced_synthesis"  # Continue anyway
            return state

    async def route_to_enhanced_composer(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Route to enhanced newsletter composer"""
        try:
            logger.info("🔄 Orchestrator: Routing to Enhanced Newsletter Composer")
            
            # Check if we have enhanced content
            has_enhanced_content = (
                len(state.get("pattern_analyses", [])) > 0 or
                len(state.get("context_analyses", {}).get("articles", [])) > 0 or
                len(state.get("voiced_content", {}).get("summaries", [])) > 0
            )
            
            if has_enhanced_content:
                decision = {
                    "step": "route_to_enhanced_composer",
                    "timestamp": datetime.now().isoformat(),
                    "decision": "proceed_with_enhanced_newsletter",
                    "reason": "Enhanced content available - creating sophisticated newsletter",
                    "enhancements_available": True
                }
                state["current_step"] = "enhanced_synthesis"
            else:
                decision = {
                    "step": "route_to_enhanced_composer", 
                    "timestamp": datetime.now().isoformat(),
                    "decision": "use_basic_newsletter",
                    "reason": "No enhanced content available - using basic newsletter",
                    "enhancements_available": False
                }
                state["current_step"] = "synthesis"  # Use basic composer
            
            state["orchestrator_decisions"].append(decision)
            state["validation_passed"]["pre_enhanced_synthesis"] = True
            
            logger.info("✅ Orchestrator: Successfully routed to newsletter composition")
            return state
            
        except Exception as e:
            logger.error(f"❌ Orchestrator: Failed to route to enhanced composer: {str(e)}")
            state.setdefault("synthesis_errors", []).append(f"Enhanced composer routing error: {str(e)}")
            state["current_step"] = "synthesis"  # Fall back to basic
            return state

    async def finalize_workflow(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Finalize workflow and prepare output"""
        try:
            logger.info("[SUCCESS] Orchestrator: Finalizing workflow")
            
            # Calculate overall quality score including new phases
            quality_scores = state.get("quality_scores", {})
            overall_quality = sum(quality_scores.values()) / len(quality_scores) if quality_scores else 0.8
            
            # Prepare final output with enhanced metrics
            final_output = {
                "digest_id": state.get("digest_id", f"digest_{datetime.now().strftime('%Y%m%d_%H%M%S')}"),
                "generated_at": datetime.now().isoformat(),
                "workflow_duration": await self._calculate_workflow_duration(state),
                "overall_quality_score": overall_quality,
                "articles_processed": len(state.get("processed_articles", [])),
                "summaries_generated": len(state.get("summaries", [])),
                "bias_analyses_completed": len(state.get("bias_analyses", [])),
                "patterns_identified": len(state.get("pattern_analyses", [])),
                "context_analyses_completed": len(state.get("context_analyses", {}).get("articles", [])) + len(state.get("context_analyses", {}).get("patterns", [])),
                "content_voiced": len(state.get("voiced_content", {}).get("summaries", [])) + len(state.get("voiced_content", {}).get("patterns", [])),
                "orchestrator_decisions": state.get("orchestrator_decisions", []),
                "errors_encountered": self._count_total_errors(state)
            }
            
            decision = {
                "step": "finalize_workflow",
                "timestamp": datetime.now().isoformat(),
                "decision": "workflow_completed",
                "reason": f"Workflow completed successfully with quality score: {overall_quality:.2f}",
                "final_metrics": final_output
            }
            
            state["orchestrator_decisions"].append(decision)
            state["final_output"] = final_output
            state["current_step"] = "completed"
            state["completed_steps"].append("finalize")
            
            logger.info(f"[SUCCESS] Orchestrator: Workflow completed - Quality: {overall_quality:.2f}")
            return state
            
        except Exception as e:
            logger.error(f"[ERROR] Orchestrator: Workflow finalization failed: {str(e)}")
            state.setdefault("output_errors", []).append(f"Finalization error: {str(e)}")
            raise
    
    async def _determine_summarization_strategy(self, articles: List[Dict]) -> Dict[str, Any]:
        """Determine optimal summarization strategy based on article characteristics"""
        try:
            # Simple strategy based on article count and content length
            total_articles = len(articles)
            avg_content_length = sum(len(article.get('content', '')) for article in articles) / total_articles if total_articles > 0 else 0
            
            strategy = {
                "batch_size": min(5, total_articles),  # Process in small batches
                "model": "gpt-35-turbo",  # Use cost-effective model
                "max_tokens": 300 if avg_content_length > 1000 else 150,
                "parallel_processing": total_articles > 3
            }
            
            return strategy
            
        except Exception as e:
            logger.warning(f"Failed to determine summarization strategy: {str(e)}")
            return {"batch_size": 3, "model": "gpt-35-turbo", "max_tokens": 200, "parallel_processing": False}
    
    async def _create_better_prioritization(self, summaries: List[Dict]) -> Dict[str, Any]:
        """Create better prioritization for bias analysis"""
        try:
            high_priority = []
            medium_priority = []
            
            # Simple keyword-based prioritization
            high_priority_keywords = ["political", "government", "election", "controversial", "debate"]
            medium_priority_keywords = ["policy", "law", "bill", "regulation", "trump", "biden"]
            
            for i, summary in enumerate(summaries):
                content = f"{summary.get('article_title', '')} {summary.get('summary', '')}".lower()
                
                # Check for high priority keywords
                high_match = any(keyword in content for keyword in high_priority_keywords)
                medium_match = any(keyword in content for keyword in medium_priority_keywords)
                
                if high_match:
                    high_priority.append(i)
                elif medium_match:
                    medium_priority.append(i)
            
            # [OK] FIX: Ensure we have at least some articles to analyze
            if not high_priority and not medium_priority:
                # No keywords found, use first few articles
                high_priority = list(range(min(2, len(summaries))))
                medium_priority = list(range(2, min(4, len(summaries))))
            
            return {
                "high_priority": high_priority,
                "medium_priority": medium_priority,
                "low_priority": [],  # We don't analyze low priority
                "total_articles": len(summaries)
            }
            
        except Exception as e:
            logger.warning(f"Prioritization creation failed: {str(e)}")
            # Fallback: analyze first few articles
            return {
                "high_priority": list(range(min(3, len(summaries)))),
                "medium_priority": [],
                "low_priority": [],
                "total_articles": len(summaries)
            }
    
    async def _prioritize_bias_analysis(self, summaries: List[Dict]) -> Dict[str, Any]:
        """Prioritize articles for bias analysis across ALL categories"""
        try:
            high_priority = []
            medium_priority = []
            low_priority = []
            
            # 🚨 EXPANDED KEYWORD SETS FOR ALL CATEGORIES
            
            # Political/Government (existing)
            political_keywords = [
                "political", "government", "election", "policy", "controversial", 
                "debate", "protest", "law", "bill", "regulation", "administration",
                "congress", "senate", "white house", "supreme court", "voting",
                "partisan", "democrat", "republican", "left-wing", "right-wing",
                "immigration", "climate change", "healthcare", "tax", "budget"
            ]
            
            # 🆕 BUSINESS BIAS INDICATORS
            business_bias_keywords = [
                "crash", "collapse", "doom", "disaster", "crisis", "panic", 
                "skyrocket", "surge", "plummet", "plunge", "record high", "record low",
                "bubble", "meltdown", "winning", "losing", "beat expectations",
                "missed expectations", "layoff", "firing", "bankruptcy", "merger",
                "acquisition", "monopoly", "antitrust", "regulation", "lawsuit"
            ]
            
            # 🆕 TECHNOLOGY HYPE INDICATORS
            tech_hype_keywords = [
                "revolutionary", "breakthrough", "game-changing", "disruptive",
                "will replace", "will destroy", "end of", "death of", "threat",
                "danger", "warning", "ethical concerns", "privacy", "security",
                "surveillance", "bias in ai", "job loss", "automation", "robot",
                "singularity", "superintelligence", "unprecedented", "transform"
            ]
            
            # 🆕 SCIENCE SENSATIONALISM
            science_sensational_keywords = [
                "breakthrough", "groundbreaking", "astonishing", "shocking",
                "unprecedented", "miracle", "cure", "secret", "hidden",
                "scientists stunned", "experts baffled", "mystery solved",
                "revolutionize", "change everything", "what they don't want you to know"
            ]
            
            # 🆕 HEALTH/FINANCE FEAR MONGERING
            fear_keywords = [
                "warning", "danger", "risk", "alarming", "concern", "fear",
                "threat", "crisis", "emergency", "urgent", "must read", "shocking",
                "you won't believe", "what they're not telling you", "secret"
            ]
            
            # 🆕 LOADED/EMOTIONAL LANGUAGE
            emotional_language = [
                "slams", "blasts", "rages", "explodes", "destroys", "annihilates",
                "humble", "crush", "dominate", "win", "lose", "beat", "destroy"
            ]
            
            # COMBINE ALL KEYWORD SETS
            all_bias_indicators = (
                political_keywords + business_bias_keywords + tech_hype_keywords +
                science_sensational_keywords + fear_keywords + emotional_language
            )
            
            for i, summary in enumerate(summaries):
                # Combine title and summary for analysis
                content = f"{summary.get('article_title', '')} {summary.get('summary', '')}".lower()
                
                # Count bias indicators across ALL categories
                bias_indicator_count = sum(1 for keyword in all_bias_indicators if keyword in content)
                
                # [TARGET] ENHANCED PRIORITY LOGIC:
                if bias_indicator_count >= 2:
                    # HIGH PRIORITY: Multiple bias indicators = needs analysis
                    high_priority.append(i)
                    logger.debug(f"🔴 High priority: Article {i} has {bias_indicator_count} bias indicators")
                    
                elif bias_indicator_count == 1:
                    # MEDIUM PRIORITY: One bias indicator = worth checking
                    medium_priority.append(i)
                    logger.debug(f"🟡 Medium priority: Article {i} has 1 bias indicator")
                    
                else:
                    # LOW PRIORITY: No bias indicators = probably balanced
                    low_priority.append(i)
                    logger.debug(f"🟢 Low priority: Article {i} has no bias indicators")
            
            logger.info(f"[TARGET] Priority Analysis: {len(high_priority)} high, {len(medium_priority)} medium, {len(low_priority)} low")
            
            return {
                "high_priority": high_priority,
                "medium_priority": medium_priority,  
                "low_priority": low_priority,
                "total_articles": len(summaries),
                "high_priority_count": len(high_priority),
                "bias_indicators_found": bias_indicator_count if 'bias_indicator_count' in locals() else 0,
                "reasoning": f"Found {len(high_priority)} high-priority articles across all categories"
            }
            
        except Exception as e:
            logger.error(f"Enhanced priority analysis failed: {str(e)}")
            # Fallback: analyze first 2-3 articles
            fallback_count = min(3, len(summaries))
            return {
                "high_priority": list(range(fallback_count)),
                "medium_priority": [],
                "low_priority": [],
                "total_articles": len(summaries),
                "fallback_used": True,
                "error": str(e)
            }
    
    async def _calculate_workflow_duration(self, state: Dict[str, Any]) -> float:
        """Calculate total workflow duration in seconds"""
        try:
            start_time = datetime.fromisoformat(state.get("workflow_started_at", datetime.now().isoformat()))
            end_time = datetime.now()
            return (end_time - start_time).total_seconds()
        except:
            return 0.0
    
    def _count_total_errors(self, state: Dict[str, Any]) -> int:
        """Count total errors across all phases"""
        error_fields = ["collection_errors", "processing_errors", "summarization_errors", 
                       "bias_analysis_errors", "synthesis_errors", "output_errors",
                       "pattern_analysis_errors", "context_errors", "voice_errors"]
        return sum(len(state.get(field, [])) for field in error_fields)

# Global orchestrator instance
orchestrator = OrchestratorAgent()