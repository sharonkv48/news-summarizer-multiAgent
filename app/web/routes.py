# FastAPI endpoints
from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, HTTPException, Query, WebSocket, WebSocketDisconnect, BackgroundTasks
from pydantic import BaseModel, Field
import json

from ..core.config import settings
from ..core.graph import news_digest_graph
from ..core.state import create_initial_state
from ..utils.logger import logger
from ..services.storage import newsletter_exporter
from ..services.cache import cache_manager
from ..services.email_sender import email_sender  # ADD THIS

router = APIRouter()

# Pydantic models for request/response
class DigestRequest(BaseModel):
    categories: List[str] = Field(..., description="News categories to include")
    max_articles: int = Field(default=20, ge=1, le=100, description="Maximum articles to process")
    user_preferences: Optional[dict] = Field(default={}, description="User preferences for personalization")
    email: Optional[str] = Field(None, description="Optional email address to send newsletter")  # NEW

# Add enhanced options to user_preferences examples:
"""
Enhanced User Preferences Example:
{
  "newsletter_template": "analytical",  // analytical, narrative, comprehensive
  "collection_strategy": "balanced",
  "voice_profile": "informed_analyst"   // informed_analyst, witty_observer, skeptical_investigator, concise_reporter
}
"""

class DigestResponse(BaseModel):
    digest_id: str
    status: str
    message: str
    estimated_time: Optional[float] = None
    websocket_url: Optional[str] = None
    email_sent: Optional[bool] = None  # NEW

async def _store_digest_result(final_state: Dict[str, Any]):
    """Store digest results with circular reference handling"""
    try:
        digest_id = final_state.get("digest_id")
        if not digest_id:
            logger.warning("No digest_id in final_state, cannot store result")
            return
        
        # [OK] FIX: Create a clean, serializable copy of the state
        clean_state = _create_serializable_state(final_state)
        
        # Store the clean state
        await cache_manager.set("digests", digest_id, clean_state, ttl_hours=24)
        logger.info(f"[CACHE] Stored clean digest result: {digest_id}")
        
    except Exception as e:
        logger.error(f"Failed to store digest result: {str(e)}")

def _create_serializable_state(state: Dict[str, Any]) -> Dict[str, Any]:
    """Create a JSON-serializable copy of the state without circular references"""
    try:
        # Convert to JSON and back to remove any non-serializable objects
        state_json = json.dumps(state, default=_json_serializer, indent=2)
        return json.loads(state_json)
    except Exception as e:
        logger.error(f"Failed to create serializable state: {e}")
        # Fallback: create minimal state
        return {
            "digest_id": state.get("digest_id"),
            "newsletter_content": state.get("newsletter_content"),
            "enhanced_newsletter_content": state.get("enhanced_newsletter_content"),
            "final_output": state.get("final_output"),
            "summaries_count": len(state.get("summaries", [])),
            "bias_analyses_count": len(state.get("bias_analyses", [])),
            "pattern_analyses_count": len(state.get("pattern_analyses", [])),
            "context_analyses_count": len(state.get("context_analyses", {}).get("articles", [])),
            "voiced_content_count": len(state.get("voiced_content", {}).get("summaries", [])),
            "processed_articles_count": len(state.get("processed_articles", []))
        }

def _json_serializer(obj):
    """Custom JSON serializer for non-serializable objects"""
    if hasattr(obj, '__dict__'):
        # Serialize objects by converting to dict
        return obj.__dict__
    elif hasattr(obj, 'isoformat'):
        # Serialize datetime objects
        return obj.isoformat()
    else:
        # For other non-serializable types, return string representation
        return str(obj)

@router.post("/digest", response_model=DigestResponse)
async def generate_digest(
    request: DigestRequest,
    background_tasks: BackgroundTasks  # NEW
):
    """Generate a news digest with optional email delivery"""
    try:
        logger.info(f"Received enhanced digest request for categories: {request.categories}")
        
        # Validate categories
        valid_categories = ["technology", "business", "politics", "science", "health", "sports", "entertainment"]
        invalid_categories = [cat for cat in request.categories if cat not in valid_categories]
        
        if invalid_categories:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid categories: {invalid_categories}. Valid categories: {valid_categories}"
            )
        
        # Validate voice profile if provided
        if request.user_preferences and "voice_profile" in request.user_preferences:
            valid_voices = ["informed_analyst", "witty_observer", "skeptical_investigator", "concise_reporter"]
            if request.user_preferences["voice_profile"] not in valid_voices:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid voice profile. Valid options: {valid_voices}"
                )
        
        # Validate email if provided
        email_sent = False
        if request.email:
            import re
            email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            if not re.match(email_pattern, request.email):
                raise HTTPException(
                    status_code=400,
                    detail="Invalid email format"
                )
        
        # [OK] FIX: Create digest_id first
        digest_id = f"digest_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Use proper state initialization
        from app.core.state import create_initial_state
        
        # Create properly initialized state
        initial_state = create_initial_state(
            categories=request.categories,
            max_articles=request.max_articles,
            user_preferences=request.user_preferences or {}
        )
        
        # [OK] FIX: Set digest_id in initial state
        initial_state["digest_id"] = digest_id
        
        logger.info("🚀 Starting Enhanced LangGraph workflow...")
        
        # Run the enhanced workflow
        try:
            final_state = await news_digest_graph.run(initial_state)
        except Exception as e:
            logger.error(f"❌ Enhanced workflow failed: {str(e)}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Workflow execution failed: {str(e)}")
        
        # [OK] FIX: Ensure digest_id is preserved in final_state
        if "digest_id" not in final_state:
            final_state["digest_id"] = digest_id
            logger.info(f"[PROCESS] Added missing digest_id to final_state: {digest_id}")
        
        # Store the result
        await _store_digest_result(final_state)
        
        # Export to files - check both newsletter_content and enhanced_newsletter_content
        newsletter_content = final_state.get("enhanced_newsletter_content") or final_state.get("newsletter_content")
        if newsletter_content:
            from app.services.storage import newsletter_exporter
            try:
                await newsletter_exporter.export_newsletter_json(newsletter_content, digest_id)
                await newsletter_exporter.export_newsletter_html(newsletter_content, digest_id)
                await newsletter_exporter.export_newsletter_markdown(newsletter_content, digest_id)
                logger.info(f"📄 Newsletter exported to files: {digest_id}")
            except Exception as export_error:
                logger.error(f"Newsletter export failed: {export_error}")
        
        # Send email in background if provided
        if request.email and newsletter_content:
            background_tasks.add_task(
                send_newsletter_email_background,
                digest_id,
                request.email,
                newsletter_content
            )
            email_sent = True
            logger.info(f"📧 Email queued for sending to {request.email}")
        
        # Calculate estimated time (rounded)
        estimated_time = final_state.get("final_output", {}).get("workflow_duration", 0)
        
        return DigestResponse(
            digest_id=final_state.get("digest_id", digest_id),
            status="completed",
            message="Enhanced digest generation completed successfully" + (" + email queued" if email_sent else ""),
            estimated_time=round(estimated_time),
            websocket_url=f"/api/v1/ws/digest-progress/{digest_id}",
            email_sent=email_sent  # NEW
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating enhanced digest: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to generate digest: {str(e)}")

# NEW: Background email sending function
async def send_newsletter_email_background(digest_id: str, email: str, newsletter_data: Dict[str, Any]):
    """Send newsletter email in background"""
    try:
        success = await email_sender.send_newsletter_email(digest_id, email, newsletter_data)
        if success:
            logger.info(f"✅ Newsletter email delivered to {email}")
        else:
            logger.error(f"❌ Failed to deliver email to {email}")
    except Exception as e:
        logger.error(f"❌ Background email sending failed for {email}: {str(e)}")

@router.get("/sources")
async def get_news_sources():
    """Get available news sources and categories"""
    return {
        "sources": {
            "news_api": {
                "categories": ["technology", "business", "politics", "science", "health", "sports", "entertainment"],
                "description": "Global news coverage"
            },
            "rss_feeds": {
                "categories": ["technology", "business", "politics"],
                "description": "Direct from publisher feeds"
            }
        },
        "supported_languages": ["en"],
        "max_articles_per_request": settings.MAX_ARTICLES_PER_REQUEST
    }

@router.websocket("/ws/digest-progress/{digest_id}")
async def websocket_digest_progress(websocket: WebSocket, digest_id: str):
    """WebSocket endpoint for real-time progress updates"""
    await websocket.accept()
    
    try:
        logger.info(f"WebSocket connected for digest: {digest_id}")
        
        # Send initial connection confirmation
        await websocket.send_json({
            "type": "connection_established",
            "digest_id": digest_id,
            "message": "Connected to progress updates"
        })
        
        # TODO: Integrate with actual workflow progress
        # For now, simulate enhanced progress updates
        progress_steps = [
            {"step": "collecting_news", "progress": 15, "message": "Fetching news articles..."},
            {"step": "summarizing", "progress": 30, "message": "Generating summaries..."},
            {"step": "analyzing_bias", "progress": 45, "message": "Analyzing perspectives..."},
            {"step": "analyzing_patterns", "progress": 60, "message": "Identifying patterns..."},
            {"step": "adding_context", "progress": 75, "message": "Adding context..."},
            {"step": "applying_voice", "progress": 90, "message": "Applying editorial voice..."},
            {"step": "synthesizing", "progress": 100, "message": "Creating final digest..."},
        ]
        
        for step in progress_steps:
            await websocket.send_json({
                "type": "progress_update",
                "digest_id": digest_id,
                **step
            })
            # Simulate processing time
            import asyncio
            await asyncio.sleep(2)
        
        # Send completion
        await websocket.send_json({
            "type": "completed",
            "digest_id": digest_id,
            "message": "Enhanced digest generation completed successfully"
        })
        
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for digest: {digest_id}")
    except Exception as e:
        logger.error(f"WebSocket error for {digest_id}: {str(e)}")
        try:
            await websocket.send_json({
                "type": "error",
                "digest_id": digest_id,
                "message": f"Processing error: {str(e)}"
            })
        except:
            pass

@router.get("/cache/status")
async def get_cache_status():
    """Get cache status and statistics"""
    try:
        status = await cache_manager.get_status()
        return status
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get cache status: {str(e)}")

@router.delete("/cache/{category}")
async def clear_cache_category(category: str):
    """Clear cache for a specific category"""
    try:
        count = await cache_manager.clear_category(category)
        return {
            "message": f"Cleared {count} cache entries for category: {category}",
            "cleared_entries": count
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to clear cache: {str(e)}")

@router.get("/digest/{digest_id}/export")
async def export_digest(
    digest_id: str,
    format: str = Query("json", regex="^(json|html|markdown)$")
):
    """Export digest in various formats"""
    try:
        # [OK] FIX: Get real newsletter data
        digest_data = await cache_manager.get("digests", digest_id)
        
        if not digest_data:
            raise HTTPException(status_code=404, detail=f"Digest not found: {digest_id}")
        
        # Check both newsletter_content and enhanced_newsletter_content
        newsletter = digest_data.get("enhanced_newsletter_content") or digest_data.get("newsletter_content", {})
        
        if not newsletter:
            raise HTTPException(status_code=404, detail=f"No newsletter content found for: {digest_id}")
        
        if format == "json":
            filepath = await newsletter_exporter.export_newsletter_json(newsletter, digest_id)
        elif format == "html":
            filepath = await newsletter_exporter.export_newsletter_html(newsletter, digest_id)
        elif format == "markdown":
            filepath = await newsletter_exporter.export_newsletter_markdown(newsletter, digest_id)
        else:
            raise HTTPException(status_code=400, detail="Unsupported format")
        
        return {
            "message": f"Digest exported as {format}",
            "digest_id": digest_id,
            "format": format,
            "filepath": filepath
        }
        
    except Exception as e:
        logger.error(f"Export failed for {digest_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")

@router.get("/digest/{digest_id}")
async def get_digest(digest_id: str):
    """Get digest results by ID - REMOVE MOCK DATA"""
    try:
        # [OK] FIX: Only get real data from cache
        digest_data = await cache_manager.get("digests", digest_id)
        
        if not digest_data:
            # Also check if we have newsletter files
            from app.services.storage import newsletter_exporter
            import os
            
            newsletter_path = os.path.join("data/outputs", f"{digest_id}_newsletter.json")
            if os.path.exists(newsletter_path):
                try:
                    import json
                    with open(newsletter_path, 'r') as f:
                        newsletter_content = json.load(f)
                    
                    return {
                        "digest_id": digest_id,
                        "status": "completed",
                        "newsletter": newsletter_content,
                        "metadata": {
                            "source": "file_system",
                            "file_path": newsletter_path
                        }
                    }
                except Exception as file_error:
                    logger.warning(f"Failed to read newsletter file: {file_error}")
            
            raise HTTPException(status_code=404, detail=f"Digest not found: {digest_id}")
        
        # Return real data with enhanced content
        return {
            "digest_id": digest_id,
            "status": "completed",
            "newsletter": digest_data.get("enhanced_newsletter_content") or digest_data.get("newsletter_content", {}),
            "metadata": digest_data.get("final_output", {}),
            "workflow_data": {
                "articles_processed": len(digest_data.get("processed_articles", [])),
                "summaries_generated": len(digest_data.get("summaries", [])),
                "bias_analyses_completed": len(digest_data.get("bias_analyses", [])),
                "patterns_identified": len(digest_data.get("pattern_analyses", [])),
                "context_analyses_completed": len(digest_data.get("context_analyses", {}).get("articles", [])),
                "content_voiced": len(digest_data.get("voiced_content", {}).get("summaries", [])),
                "workflow_duration": digest_data.get("final_output", {}).get("workflow_duration", 0),
                "enhancements_applied": bool(digest_data.get("enhanced_newsletter_content"))
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to retrieve digest {digest_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve digest: {str(e)}")

# Add endpoint to get available voice profiles
@router.get("/voice-profiles")
async def get_voice_profiles():
    """Get available editorial voice profiles"""
    try:
        from app.agents.voice_agent import voice_agent
        return voice_agent.get_available_voices()
    except Exception as e:
        logger.error(f"Failed to get voice profiles: {str(e)}")
        # Fallback response
        return {
            "voice_profiles": [
                {
                    "id": "informed_analyst",
                    "name": "Informed Analyst",
                    "description": "Balanced, analytical perspective with deep insights"
                },
                {
                    "id": "witty_observer", 
                    "name": "Witty Observer",
                    "description": "Engaging, conversational tone with clever observations"
                },
                {
                    "id": "skeptical_investigator",
                    "name": "Skeptical Investigator", 
                    "description": "Critical, questioning approach that challenges assumptions"
                },
                {
                    "id": "concise_reporter",
                    "name": "Concise Reporter",
                    "description": "Direct, factual reporting without embellishment"
                }
            ]
        }

# Add endpoint to get enhanced newsletter templates
@router.get("/newsletter-templates")
async def get_newsletter_templates():
    """Get available newsletter templates"""
    try:
        from app.agents.enhanced_newsletter_composer import enhanced_newsletter_composer
        return enhanced_newsletter_composer.newsletter_templates
    except Exception as e:
        logger.error(f"Failed to get newsletter templates: {str(e)}")
        # Fallback response
        return {
            "templates": [
                {
                    "id": "analytical",
                    "name": "Analytical Digest",
                    "description": "In-depth analysis with pattern recognition and contextual insights"
                },
                {
                    "id": "narrative", 
                    "name": "Narrative Story",
                    "description": "Story-driven format that connects related news developments"
                },
                {
                    "id": "comprehensive",
                    "name": "Comprehensive Overview",
                    "description": "Complete coverage with multiple perspectives and deep dives"
                },
                {
                    "id": "executive",
                    "name": "Executive Briefing", 
                    "description": "Concise, action-oriented summary for busy professionals"
                }
            ]
        }