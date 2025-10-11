# LangGraph workflow
import logging
from typing import Dict, Any
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages  # [OK] ADD THIS LINE
from datetime import datetime

# Your other imports
from ..agents.summarizer import summarizer
from ..agents.bias_analyst import bias_analyst
from ..agents.newsletter_composer import newsletter_composer
from .state import NewsState, create_initial_state
from .config import settings
from ..agents.orchestrator import orchestrator
from ..agents.news_collector import news_collector
from ..agents.pattern_analyst import pattern_analyst  # NEW
from ..agents.context_interpreter import context_interpreter  # NEW
from ..agents.voice_agent import voice_agent  # NEW
from ..agents.enhanced_newsletter_composer import enhanced_newsletter_composer  # NEW
from ..utils.logger import logger


class NewsDigestGraph:
    """Enhanced LangGraph workflow for news digest generation"""
    
    def __init__(self):
        self.graph = None
        self._build_enhanced_graph()
    
    def _build_enhanced_graph(self) -> None:
        """Build the enhanced LangGraph workflow with new agents"""
        logger.info("🕸️ Building Enhanced LangGraph workflow")
        
        # Create graph builder
        workflow = StateGraph(NewsState)
        
        # Add all nodes (agents)
        workflow.add_node("initialize", self._initialize_workflow)
        workflow.add_node("collect_news", self._collect_news)
        workflow.add_node("validate_collection", self._validate_collection)
        workflow.add_node("process_articles", self._process_articles)
        workflow.add_node("summarize_articles", self._summarize_articles)
        workflow.add_node("validate_summarization", self._validate_summarization)
        workflow.add_node("analyze_bias", self._analyze_bias)
        workflow.add_node("validate_bias_analysis", self._validate_bias_analysis)
        
        # NEW: Enhanced analysis nodes
        workflow.add_node("analyze_patterns", self._analyze_patterns)
        workflow.add_node("validate_pattern_analysis", self._validate_pattern_analysis)
        workflow.add_node("add_context", self._add_context)
        workflow.add_node("validate_context", self._validate_context)
        workflow.add_node("apply_voice", self._apply_voice)
        workflow.add_node("validate_voice", self._validate_voice)
        
        # Newsletter composition nodes
        workflow.add_node("route_to_composer", self._route_to_composer)
        workflow.add_node("synthesize_newsletter", self._synthesize_newsletter)
        workflow.add_node("synthesize_enhanced_newsletter", self._synthesize_enhanced_newsletter)
        workflow.add_node("finalize", self._finalize_workflow)
        
        # Define enhanced workflow edges
        workflow.set_entry_point("initialize")
        
        # Core pipeline
        workflow.add_edge("initialize", "collect_news")
        workflow.add_edge("collect_news", "validate_collection")
        workflow.add_conditional_edges(
            "validate_collection",
            self._should_retry_collection,
            {
                "retry": "collect_news",
                "continue": "process_articles"
            }
        )
        workflow.add_edge("process_articles", "summarize_articles")
        workflow.add_edge("summarize_articles", "validate_summarization")
        workflow.add_conditional_edges(
            "validate_summarization",
            self._should_retry_summarization,
            {
                "retry": "summarize_articles",
                "continue": "analyze_bias"
            }
        )
        workflow.add_edge("analyze_bias", "validate_bias_analysis")
        workflow.add_edge("validate_bias_analysis", "analyze_patterns")  # NEW: Go to pattern analysis
        
        # Enhanced analysis pipeline
        workflow.add_edge("analyze_patterns", "validate_pattern_analysis")
        workflow.add_edge("validate_pattern_analysis", "add_context")
        workflow.add_edge("add_context", "validate_context")
        workflow.add_edge("validate_context", "apply_voice")
        workflow.add_edge("apply_voice", "validate_voice")
        workflow.add_edge("validate_voice", "route_to_composer")
        
        # Newsletter composition decision
        workflow.add_conditional_edges(
            "route_to_composer",
            self._should_use_enhanced_composer,
            {
                "enhanced": "synthesize_enhanced_newsletter",
                "basic": "synthesize_newsletter"
            }
        )
        
        # Finalize
        workflow.add_edge("synthesize_newsletter", "finalize")
        workflow.add_edge("synthesize_enhanced_newsletter", "finalize")
        workflow.add_edge("finalize", END)
        
        # Compile graph
        self.graph = workflow.compile()
        
        logger.info("✅ Enhanced LangGraph workflow built successfully")
    
    async def _initialize_workflow(self, state: NewsState) -> NewsState:
        """Initialize workflow"""
        return await orchestrator.initialize_workflow(state)
    
    async def _collect_news(self, state: NewsState) -> NewsState:
        """Collect news articles"""
        # First, orchestrator routes to collector
        state = await orchestrator.route_to_collector(state)
        # Then collector does its work
        return await news_collector.collect_news(state)
    
    async def _validate_collection(self, state: NewsState) -> NewsState:
        """Validate collection results"""
        return await orchestrator.validate_collection_results(state)
    
    async def _process_articles(self, state: NewsState) -> NewsState:
        """Process and clean articles"""
        return await news_collector.process_articles(state)
    
    async def _summarize_articles(self, state: NewsState) -> NewsState:
        """Summarize articles"""
        # Orchestrator routes to summarizer with strategy
        state = await orchestrator.route_to_summarizer(state)
        # Summarizer does its work
        return await summarizer.summarize_articles(state)
    
    async def _validate_summarization(self, state: NewsState) -> NewsState:
        """Validate summarization results"""
        return await orchestrator.validate_summarization_results(state)
    
    async def _analyze_bias(self, state: NewsState) -> NewsState:
        """Analyze bias in articles"""
        # Orchestrator routes to bias analyst
        state = await orchestrator.route_to_bias_analyst(state)
        # Bias analyst does its work
        return await bias_analyst.analyze_bias(state)
    
    async def _validate_bias_analysis(self, state: NewsState) -> NewsState:
        """Validate bias analysis results"""
        return await orchestrator.validate_bias_analysis_results(state)

    async def _analyze_patterns(self, state: NewsState) -> NewsState:
        """Analyze patterns across articles"""
        return await pattern_analyst.analyze_patterns(state)
    
    async def _validate_pattern_analysis(self, state: NewsState) -> NewsState:
        """Validate pattern analysis results"""
        return await orchestrator.validate_pattern_analysis_results(state)
    
    async def _add_context(self, state: NewsState) -> NewsState:
        """Add context to articles and patterns"""
        return await context_interpreter.add_context(state)
    
    async def _validate_context(self, state: NewsState) -> NewsState:
        """Validate context interpretation results"""
        return await orchestrator.validate_context_interpretation_results(state)
    
    async def _apply_voice(self, state: NewsState) -> NewsState:
        """Apply editorial voice to content"""
        return await voice_agent.apply_voice(state)
    
    async def _validate_voice(self, state: NewsState) -> NewsState:
        """Validate voice application results"""
        return await orchestrator.validate_voice_application_results(state)
    
    async def _route_to_composer(self, state: NewsState) -> NewsState:
        """Route to appropriate newsletter composer"""
        return await orchestrator.route_to_enhanced_composer(state)
    
    async def _synthesize_newsletter(self, state: NewsState) -> NewsState:
        """Synthesize final newsletter"""
        return await newsletter_composer.create_newsletter(state)
    
    async def _synthesize_enhanced_newsletter(self, state: NewsState) -> NewsState:
        """Synthesize enhanced newsletter"""
        return await enhanced_newsletter_composer.create_enhanced_newsletter(state)
    
    async def _finalize_workflow(self, state: NewsState) -> NewsState:
        """Finalize workflow with export error handling"""
        try:
            logger.info("🎉 Orchestrator: Finalizing workflow")
            
            # Calculate overall quality score
            quality_scores = state.get("quality_scores", {})
            overall_quality = sum(quality_scores.values()) / len(quality_scores) if quality_scores else 0.8
            
            # Prepare final output
            final_output = {
                "digest_id": state.get("digest_id", f"digest_{datetime.now().strftime('%Y%m%d_%H%M%S')}"),
                "generated_at": datetime.now().isoformat(),
                "workflow_duration": await self._calculate_workflow_duration(state),
                "overall_quality_score": overall_quality,
                "articles_processed": len(state.get("processed_articles", [])),
                "summaries_generated": len(state.get("summaries", [])),
                "bias_analyses_completed": len(state.get("bias_analyses", [])),
                "pattern_analyses_completed": len(state.get("pattern_analyses", [])),  # NEW
                "orchestrator_decisions": state.get("orchestrator_decisions", []),
                "errors_encountered": self._count_total_errors(state)
            }
            
            # ✅ FIX: Handle export with error recovery
            try:
                from app.services.storage import newsletter_exporter
                
                # Use enhanced newsletter if available, otherwise basic
                newsletter = state.get("enhanced_newsletter_content") or state.get("newsletter_content", {})
                
                if newsletter:
                    digest_id = state.get("digest_id", "unknown")
                    
                    # Export JSON (should always work)
                    json_path = await newsletter_exporter.export_newsletter_json(newsletter, digest_id)
                    final_output["exports"] = {"json": json_path}
                    
                    # Try HTML export (might fail)
                    try:
                        html_path = await newsletter_exporter.export_newsletter_html(newsletter, digest_id)
                        final_output["exports"]["html"] = html_path
                    except Exception as html_error:
                        logger.warning(f"HTML export failed (non-critical): {html_error}")
                        final_output["exports"]["html_error"] = str(html_error)
                    
                    # Try Markdown export (might fail)  
                    try:
                        md_path = await newsletter_exporter.export_newsletter_markdown(newsletter, digest_id)
                        final_output["exports"]["markdown"] = md_path
                    except Exception as md_error:
                        logger.warning(f"Markdown export failed (non-critical): {md_error}")
                        final_output["exports"]["markdown_error"] = str(md_error)
                        
            except Exception as export_error:
                logger.error(f"Export process failed: {export_error}")
                # Don't fail the whole workflow due to export errors
                final_output["exports"] = {"error": str(export_error)}
            
            state["final_output"] = final_output
            state["current_step"] = "completed"
            state["completed_steps"].append("finalize")
            
            logger.info(f"🎉 Orchestrator: Workflow completed - Quality: {overall_quality:.2f}")
            return state
            
        except Exception as e:
            logger.error(f"❌ Orchestrator: Workflow finalization failed: {str(e)}")
            state.setdefault("output_errors", []).append(f"Finalization error: {str(e)}")
            return state
    
    def _should_retry_collection(self, state: NewsState) -> str:
        """Determine if collection should be retried"""
        retry_count = state.get("retry_count", {}).get("collection", 0)
        max_retries = settings.MAX_RETRY_ATTEMPTS
        
        if retry_count < max_retries and not state.get("raw_articles"):
            return "retry"
        return "continue"
    
    def _should_retry_summarization(self, state: NewsState) -> str:
        """Determine if summarization should be retried"""
        retry_count = state.get("retry_count", {}).get("summarization", 0)
        max_retries = settings.MAX_RETRY_ATTEMPTS
        summaries = state.get("summaries", [])
        processed_articles = state.get("processed_articles", [])
        
        success_rate = len(summaries) / len(processed_articles) if processed_articles else 0
        
        if retry_count < max_retries and success_rate < 0.5:
            return "retry"
        return "continue"
    
    def _should_use_enhanced_composer(self, state: NewsState) -> str:
        """Determine whether to use enhanced or basic composer"""
        # Use enhanced if we have patterns, context, or voiced content
        has_enhancements = (
            len(state.get("pattern_analyses", [])) > 0 or
            len(state.get("context_analyses", {}).get("articles", [])) > 0 or
            len(state.get("voiced_content", {}).get("summaries", [])) > 0
        )
        
        return "enhanced" if has_enhancements else "basic"
    
    async def _calculate_workflow_duration(self, state: NewsState) -> float:
        """Calculate total workflow duration in seconds"""
        try:
            start_time = datetime.fromisoformat(state.get("workflow_started_at", datetime.now().isoformat()))
            end_time = datetime.now()
            return (end_time - start_time).total_seconds()
        except:
            return 0.0
    
    def _count_total_errors(self, state: NewsState) -> int:
        """Count total errors across all phases"""
        error_fields = ["collection_errors", "processing_errors", "summarization_errors", 
                       "bias_analysis_errors", "synthesis_errors", "output_errors",
                       "pattern_analysis_errors", "context_errors", "voice_errors"]
        return sum(len(state.get(field, [])) for field in error_fields)
    
    async def run(self, initial_state: Dict[str, Any]) -> Dict[str, Any]:
        """Run the news digest workflow with better state handling"""
        try:
            logger.info("[START] Starting enhanced news digest workflow")
            
            # Use proper state initialization
            from .state import create_initial_state
            
            news_state = create_initial_state(
                categories=initial_state.get("categories", []),
                max_articles=initial_state.get("max_articles", 20),
                user_preferences=initial_state.get("user_preferences", {})
            )
            
            # Add digest_id
            if "digest_id" in initial_state:
                news_state["digest_id"] = initial_state["digest_id"]
            
            # Execute graph
            final_state = await self.graph.ainvoke(news_state)
            
            # [OK] FIX: Convert to simple dict first
            final_dict = dict(final_state)
            
            # [OK] FIX: Ensure digest_id is present for export
            if "digest_id" not in final_dict or not final_dict["digest_id"]:
                final_dict["digest_id"] = initial_state.get("digest_id", f"digest_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
            
            logger.info(f"[PROCESS] Added digest_id to final state: {final_dict['digest_id']}")
            
            # Export newsletter to files - check both newsletter_content and enhanced_newsletter_content
            newsletter_content = final_dict.get("enhanced_newsletter_content") or final_dict.get("newsletter_content")
            if newsletter_content:
                from ..services.storage import newsletter_exporter
                try:
                    await newsletter_exporter.export_newsletter_json(newsletter_content, final_dict["digest_id"])
                    await newsletter_exporter.export_newsletter_html(newsletter_content, final_dict["digest_id"])
                    await newsletter_exporter.export_newsletter_markdown(newsletter_content, final_dict["digest_id"])
                    logger.info(f"📄 Newsletter exported to files for {final_dict['digest_id']}")
                except Exception as export_error:
                    logger.error(f"Newsletter export failed: {export_error}")
            
            logger.info("[SUCCESS] Enhanced news digest workflow completed successfully")
            return final_dict
            
        except Exception as e:
            logger.error(f"[ERROR] Enhanced news digest workflow failed: {str(e)}")
            raise

# Global graph instance
news_digest_graph = NewsDigestGraph()