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
from ..utils.logger import logger


class NewsDigestGraph:
    """LangGraph workflow for news digest generation"""
    
    def __init__(self):
        self.graph = None
        self._build_graph()
    
    def _build_graph(self) -> None:
        """Build the LangGraph workflow with proper edges"""
        logger.info("[GRAPH] Building LangGraph workflow")
        
        # Create graph builder
        workflow = StateGraph(NewsState)
        
        # Add nodes (agents)
        workflow.add_node("initialize", self._initialize_workflow)
        workflow.add_node("collect_news", self._collect_news)
        workflow.add_node("validate_collection", self._validate_collection)
        workflow.add_node("process_articles", self._process_articles)
        workflow.add_node("summarize_articles", self._summarize_articles)
        workflow.add_node("validate_summarization", self._validate_summarization)
        workflow.add_node("analyze_bias", self._analyze_bias)
        workflow.add_node("validate_bias_analysis", self._validate_bias_analysis)
        workflow.add_node("synthesize_newsletter", self._synthesize_newsletter)
        workflow.add_node("finalize", self._finalize_workflow)
        
        # [OK] FIX: Define proper workflow edges
        workflow.set_entry_point("initialize")
        
        # Main workflow path
        workflow.add_edge("initialize", "collect_news")
        workflow.add_edge("collect_news", "validate_collection")
        
        # Conditional edges for retries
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
        workflow.add_edge("validate_bias_analysis", "synthesize_newsletter")
        workflow.add_edge("synthesize_newsletter", "finalize")
        workflow.add_edge("finalize", END)  # [OK] FIX: Add proper end
        
        # Compile graph
        self.graph = workflow.compile()
        
        logger.info("[OK] LangGraph workflow built successfully")
    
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
    
    async def _synthesize_newsletter(self, state: NewsState) -> NewsState:
        """Synthesize final newsletter"""
        return await newsletter_composer.create_newsletter(state)
    
    async def _finalize_workflow(self, state: NewsState) -> NewsState:
        """Finalize workflow"""
        return await orchestrator.finalize_workflow(state)
    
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
    
    async def run(self, initial_state: Dict[str, Any]) -> Dict[str, Any]:
        """Run the news digest workflow with better state handling"""
        try:
            logger.info("[START] Starting news digest workflow")
            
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
            
            # Export newsletter to files
            newsletter_content = final_dict.get("newsletter_content")
            if newsletter_content:
                from ..services.storage import newsletter_exporter
                try:
                    await newsletter_exporter.export_newsletter_json(newsletter_content, final_dict["digest_id"])
                    await newsletter_exporter.export_newsletter_html(newsletter_content, final_dict["digest_id"])
                    await newsletter_exporter.export_newsletter_markdown(newsletter_content, final_dict["digest_id"])
                    logger.info(f"📄 Newsletter exported to files for {final_dict['digest_id']}")
                except Exception as export_error:
                    logger.error(f"Newsletter export failed: {export_error}")
            
            logger.info("[SUCCESS] News digest workflow completed successfully")
            return final_dict
            
        except Exception as e:
            logger.error(f"[ERROR] News digest workflow failed: {str(e)}")
            raise

# Global graph instance
news_digest_graph = NewsDigestGraph()