# FastAPI endpoints
from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, HTTPException, Query, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field
import json

from ..core.config import settings
from ..core.graph import news_digest_graph
from ..core.state import create_initial_state
from ..utils.logger import logger
from ..services.storage import newsletter_exporter
from ..services.cache import cache_manager

router = APIRouter()

# Pydantic models for request/response
class DigestRequest(BaseModel):
    categories: List[str] = Field(..., description="News categories to include")
    max_articles: int = Field(default=20, ge=1, le=100, description="Maximum articles to process")
    user_preferences: Optional[dict] = Field(default={}, description="User preferences for personalization")

class DigestResponse(BaseModel):
    digest_id: str
    status: str
    message: str
    estimated_time: Optional[float] = None
    websocket_url: Optional[str] = None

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
            "final_output": state.get("final_output"),
            "summaries_count": len(state.get("summaries", [])),
            "bias_analyses_count": len(state.get("bias_analyses", [])),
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
async def generate_digest(request: DigestRequest):
    """Generate a news digest with the specified parameters"""
    try:
        logger.info(f"Received digest request for categories: {request.categories}")
        
        # Validate categories
        valid_categories = ["technology", "business", "politics", "science", "health", "sports", "entertainment"]
        invalid_categories = [cat for cat in request.categories if cat not in valid_categories]
        
        if invalid_categories:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid categories: {invalid_categories}. Valid categories: {valid_categories}"
            )
        
        # [OK] FIX: Create digest_id first
        digest_id = f"digest_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Create properly initialized state
        from app.core.state import create_initial_state
        
        initial_state = create_initial_state(
            categories=request.categories,
            max_articles=request.max_articles,
            user_preferences=request.user_preferences or {}
        )
        
        # [OK] FIX: Set digest_id in initial state
        initial_state["digest_id"] = digest_id
        
        logger.info(f"[START] Starting LangGraph workflow for {digest_id}...")
        
        # Run the workflow
        try:
            final_state = await news_digest_graph.run(initial_state)
        except Exception as e:
            logger.error(f"[ERROR] LangGraph workflow failed: {str(e)}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Workflow execution failed: {str(e)}")
        
        # [OK] FIX: Ensure digest_id is preserved in final_state
        if "digest_id" not in final_state:
            final_state["digest_id"] = digest_id
            logger.info(f"[PROCESS] Added missing digest_id to final_state: {digest_id}")
        
        # Store the result
        await _store_digest_result(final_state)
        
        # Export to files
        newsletter_content = final_state.get("newsletter_content")
        if newsletter_content:
            from app.services.storage import newsletter_exporter
            try:
                await newsletter_exporter.export_newsletter_json(newsletter_content, digest_id)
                await newsletter_exporter.export_newsletter_html(newsletter_content, digest_id)
                await newsletter_exporter.export_newsletter_markdown(newsletter_content, digest_id)
                logger.info(f"📄 Newsletter exported to files: {digest_id}")
            except Exception as export_error:
                logger.error(f"Newsletter export failed: {export_error}")
        
        # Calculate estimated time
        estimated_time = final_state.get("final_output", {}).get("workflow_duration", 0)
        
        return DigestResponse(
            digest_id=digest_id,  # [OK] Use the known digest_id
            status="completed",
            message="Digest generation completed successfully",
            estimated_time=round(estimated_time),
            websocket_url=f"/api/v1/ws/digest-progress/{digest_id}"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating digest: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to generate digest: {str(e)}")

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
        # For now, simulate progress updates
        progress_steps = [
            {"step": "collecting_news", "progress": 25, "message": "Fetching news articles..."},
            {"step": "summarizing", "progress": 50, "message": "Generating summaries..."},
            {"step": "analyzing_bias", "progress": 75, "message": "Analyzing perspectives..."},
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
            "message": "Digest generation completed successfully"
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
        
        newsletter = digest_data.get("newsletter_content", {})
        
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
        
        # Return real data
        return {
            "digest_id": digest_id,
            "status": "completed",
            "newsletter": digest_data.get("newsletter_content", {}),
            "metadata": digest_data.get("final_output", {}),
            "workflow_data": {
                "articles_processed": len(digest_data.get("processed_articles", [])),
                "summaries_generated": len(digest_data.get("summaries", [])),
                "analyses_completed": len(digest_data.get("bias_analyses", [])),
                "workflow_duration": digest_data.get("final_output", {}).get("workflow_duration", 0)
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to retrieve digest {digest_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve digest: {str(e)}")