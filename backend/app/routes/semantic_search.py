from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import Optional, Dict, Any
from pydantic import BaseModel
from ..middleware.auth import get_current_user, JWTPayload
from ..services.semantic_search import semantic_search_service
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

class SearchRequest(BaseModel):
    query: str
    filters: Optional[Dict[str, Any]] = None
    limit: int = 10

class NaturalLanguageQuery(BaseModel):
    query: str

@router.post("/search")
async def semantic_search(
    search_request: SearchRequest,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Perform semantic search across meetings"""
    try:
        result = await semantic_search_service.search_meetings_semantic(
            query=search_request.query,
            user_id=current_user.user_id,
            filters=search_request.filters,
            limit=search_request.limit
        )
        
        if result["success"]:
            return {
                "success": True,
                "message": "Search completed successfully",
                "data": result
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result["error"]
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error performing semantic search: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to perform semantic search: {str(e)}"
        )

@router.post("/natural-language")
async def natural_language_search(
    query_request: NaturalLanguageQuery,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Process natural language queries"""
    try:
        result = await semantic_search_service.natural_language_query(
            query=query_request.query,
            user_id=current_user.user_id
        )
        
        if result["success"]:
            return {
                "success": True,
                "message": "Natural language query processed successfully",
                "data": result
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result["error"]
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing natural language query: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process natural language query: {str(e)}"
        )

@router.get("/similar/{meeting_id}")
async def get_similar_meetings(
    meeting_id: str,
    limit: int = Query(5, description="Maximum number of similar meetings to return"),
    current_user: JWTPayload = Depends(get_current_user)
):
    """Find meetings similar to a given meeting"""
    try:
        result = await semantic_search_service.get_similar_meetings(
            meeting_id=meeting_id,
            limit=limit
        )
        
        if result["success"]:
            return {
                "success": True,
                "message": "Similar meetings found successfully",
                "data": result
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result["error"]
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error finding similar meetings: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to find similar meetings: {str(e)}"
        )

@router.post("/embedding/{meeting_id}")
async def create_meeting_embedding(
    meeting_id: str,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Create embedding for a meeting's content"""
    try:
        # Get meeting content for embedding
        from ..database.connection import get_db_context
        from ..models.meeting import Meeting
        
        with get_db_context() as db:
            meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
            if not meeting:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Meeting not found"
                )
            
            # Check access permissions
            if current_user.role != "admin" and current_user.client_id != meeting.client_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to this meeting"
                )
        
        # Get meeting content
        content = await semantic_search_service._get_meeting_content(meeting)
        if not content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No content found for meeting"
            )
        
        # Create embedding
        result = await semantic_search_service.create_meeting_embedding(
            meeting_id=meeting_id,
            text_content=content
        )
        
        if result["success"]:
            return {
                "success": True,
                "message": "Meeting embedding created successfully",
                "data": result
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result["error"]
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating meeting embedding: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create meeting embedding: {str(e)}"
        )

@router.get("/suggestions")
async def get_search_suggestions(
    query: str = Query(..., description="Partial search query"),
    current_user: JWTPayload = Depends(get_current_user)
):
    """Get search suggestions based on partial query"""
    try:
        # Simple implementation - in production, use more sophisticated suggestions
        suggestions = [
            "meetings about project planning",
            "completed meetings last week",
            "meetings with action items",
            "meetings tagged as important",
            "meetings I organized",
            "meetings with specific participants"
        ]
        
        # Filter suggestions based on query
        filtered_suggestions = [
            suggestion for suggestion in suggestions
            if query.lower() in suggestion.lower()
        ]
        
        return {
            "success": True,
            "suggestions": filtered_suggestions[:5],
            "query": query
        }
        
    except Exception as e:
        logger.error(f"Error getting search suggestions: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get search suggestions: {str(e)}"
        )

@router.get("/history")
async def get_search_history(
    limit: int = Query(10, description="Maximum number of search queries to return"),
    current_user: JWTPayload = Depends(get_current_user)
):
    """Get user's search history"""
    try:
        # Simple implementation - in production, store and retrieve from database
        search_history = [
            {
                "query": "project planning meetings",
                "timestamp": "2024-01-15T10:30:00Z",
                "results_count": 5
            },
            {
                "query": "completed meetings last month",
                "timestamp": "2024-01-14T15:45:00Z",
                "results_count": 12
            }
        ]
        
        return {
            "success": True,
            "search_history": search_history[:limit],
            "total_queries": len(search_history)
        }
        
    except Exception as e:
        logger.error(f"Error getting search history: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get search history: {str(e)}"
        )
