from typing import TypedDict, List, Optional, Dict, Any, Annotated
from datetime import datetime
from langgraph.graph.message import add_messages 
import operator

class NewsState(TypedDict):
    """Enhanced state for news processing workflow with new agents"""
    
    # Input parameters
    categories: List[str]
    max_articles: int
    user_preferences: Dict[str, Any]
    
    # Collection phase
    raw_articles: List[Dict[str, Any]]
    collection_errors: List[str]
    
    # Processing phase
    processed_articles: List[Dict[str, Any]]
    processing_errors: List[str]
    
    # Summarization phase
    summaries: List[Dict[str, Any]]
    summarization_errors: List[str]
    
    # Bias analysis phase
    bias_analyses: List[Dict[str, Any]]
    bias_analysis_errors: List[str]
    
    # NEW: Pattern analysis phase
    pattern_analyses: List[Dict[str, Any]]
    pattern_analysis_errors: List[str]
    
    # NEW: Context interpretation phase
    context_analyses: Dict[str, Any]
    context_errors: List[str]
    
    # NEW: Voice application phase
    voiced_content: Dict[str, Any]
    voice_errors: List[str]
    
    # Synthesis phase
    clusters: List[Dict[str, Any]]
    newsletter_content: Optional[Dict[str, Any]]
    enhanced_newsletter_content: Optional[Dict[str, Any]]  # NEW
    synthesis_errors: List[str]
    
    # Output phase
    final_output: Optional[Dict[str, Any]]
    output_errors: List[str]
    
    # Orchestration metadata
    current_step: str
    completed_steps: List[str]
    retry_count: Dict[str, int]
    
    # Validation flags
    validation_passed: Dict[str, bool]
    quality_scores: Dict[str, float]
    
    # Enhanced metadata
    orchestrator_decisions: List[Dict[str, Any]]
    workflow_started_at: str
    digest_id: str

def create_initial_state(categories: List[str], max_articles: int, user_preferences: Dict = None) -> NewsState:
    """Create a properly initialized state with all enhanced fields"""
    return NewsState(
        categories=categories,
        max_articles=max_articles,
        user_preferences=user_preferences or {},
        
        # Initialize all lists to empty lists, not None
        raw_articles=[],
        collection_errors=[],
        processed_articles=[],
        processing_errors=[],
        summaries=[],
        summarization_errors=[],
        bias_analyses=[],
        bias_analysis_errors=[],
        pattern_analyses=[],  # NEW
        pattern_analysis_errors=[],  # NEW
        context_analyses={},  # NEW
        context_errors=[],  # NEW
        voiced_content={},  # NEW
        voice_errors=[],  # NEW
        clusters=[],
        newsletter_content=None,
        enhanced_newsletter_content=None,  # NEW
        synthesis_errors=[],
        final_output=None,
        output_errors=[],
        
        # Initialize metadata
        current_step="initialize",
        completed_steps=[],
        retry_count={},
        validation_passed={},
        quality_scores={},
        orchestrator_decisions=[],
        workflow_started_at=datetime.now().isoformat(),
        digest_id=""
    )