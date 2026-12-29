from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import Optional, List
from pydantic import BaseModel
from ..middleware.auth import get_current_user, JWTPayload
from ..database.connection import get_db_context
from ..models.tag import Tag
from ..models.meeting import Meeting
import logging

router = APIRouter()
logger = logging.getLogger(__name__)


class TagCreateRequest(BaseModel):
  tag_name: str
  score: Optional[float] = 1.0


class TagResponse(BaseModel):
  id: str
  tag_name: str
  score: float
  source: str
  created_by: Optional[str]
  created_at: str


@router.get("/tags")
async def get_tags(
  meeting_id: Optional[str] = Query(None, description="Filter by meeting ID"),
  source: Optional[str] = Query(None, description="Filter by source (manual, auto)"),
  current_user: JWTPayload = Depends(get_current_user),
):
  """Get tags with optional filters (role-scoped)."""
  try:
    with get_db_context() as db:
      query = db.query(Tag)

      if meeting_id:
        query = query.filter(Tag.meeting_id == meeting_id)
      if source:
        query = query.filter(Tag.source == source)

      # Role-based scoping via meeting relationship
      if current_user.role in ["customer", "organizer"]:
        query = query.join(Meeting)
        if current_user.role == "customer":
          query = query.filter(Meeting.client_id == current_user.client_id)
        else:  # organizer
          query = query.filter(Meeting.organizer_id == current_user.user_id)

      tags = query.all()

      return {
        "tags": [
          {
            "id": tag.id,
            "tag_name": tag.tag_name,
            "meeting_id": tag.meeting_id,
            "score": float(tag.score) if tag.score is not None else 1.0,
            "source": tag.source,
            "created_by": tag.created_by,
            "created_at": tag.created_at.isoformat(),
          }
          for tag in tags
        ],
        "total": len(tags),
      }

  except Exception as e:
    logger.error(f"Error getting tags: {str(e)}")
    raise HTTPException(
      status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
      detail=f"Failed to get tags: {str(e)}",
    )


@router.post("/tags/{meeting_id}")
async def create_manual_tag(
  meeting_id: str,
  body: TagCreateRequest,
  current_user: JWTPayload = Depends(get_current_user),
):
  """
  Create a manual tag for a meeting.

  Only organizers (for their meetings) and admins can create manual tags.
  """
  try:
    with get_db_context() as db:
      meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
      if not meeting:
        raise HTTPException(
          status_code=status.HTTP_404_NOT_FOUND,
          detail="Meeting not found",
        )

      # Access control: admin or same client + (if organizer) same organizer
      if current_user.role != "admin":
        if current_user.client_id != meeting.client_id:
          raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this meeting",
          )
        if current_user.role == "organizer" and meeting.organizer_id != current_user.user_id:
          raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the organizer can tag this meeting",
          )
        if current_user.role == "customer":
          raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Customers cannot create tags",
          )

      # Prevent duplicate manual tags with same name for a meeting
      existing = (
        db.query(Tag)
        .filter(
          Tag.meeting_id == meeting_id,
          Tag.tag_name == body.tag_name,
          Tag.source == "manual",
        )
        .first()
      )
      if existing:
        raise HTTPException(
          status_code=status.HTTP_400_BAD_REQUEST,
          detail="Manual tag already exists for this meeting",
        )

      tag = Tag(
        meeting_id=meeting_id,
        tag_name=body.tag_name,
        score=body.score or 1.0,
        source="manual",
        created_by=current_user.user_id,
      )
      db.add(tag)
      db.commit()
      db.refresh(tag)

      return {
        "success": True,
        "tag": {
          "id": tag.id,
          "tag_name": tag.tag_name,
          "meeting_id": tag.meeting_id,
          "score": float(tag.score) if tag.score is not None else 1.0,
          "source": tag.source,
          "created_by": tag.created_by,
          "created_at": tag.created_at.isoformat(),
        },
      }

  except HTTPException:
    raise
  except Exception as e:
    logger.error(f"Error creating tag: {str(e)}")
    raise HTTPException(
      status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
      detail=f"Failed to create tag: {str(e)}",
    )


@router.delete("/tags/{tag_id}")
async def delete_tag(
  tag_id: str,
  current_user: JWTPayload = Depends(get_current_user),
):
  """Delete a tag. Organizers/Admins only for meetings they have access to."""
  try:
    with get_db_context() as db:
      tag = db.query(Tag).filter(Tag.id == tag_id).first()
      if not tag:
        raise HTTPException(
          status_code=status.HTTP_404_NOT_FOUND,
          detail="Tag not found",
        )

      meeting = db.query(Meeting).filter(Meeting.id == tag.meeting_id).first()
      if not meeting:
        raise HTTPException(
          status_code=status.HTTP_404_NOT_FOUND,
          detail="Meeting not found for this tag",
        )

      if current_user.role != "admin":
        if current_user.client_id != meeting.client_id:
          raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this tag",
          )
        if current_user.role == "organizer" and meeting.organizer_id != current_user.user_id:
          raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the organizer can delete this tag",
          )
        if current_user.role == "customer":
          raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Customers cannot delete tags",
          )

      db.delete(tag)
      db.commit()

      return {"success": True, "message": "Tag deleted successfully"}

  except HTTPException:
    raise
  except Exception as e:
    logger.error(f"Error deleting tag: {str(e)}")
    raise HTTPException(
      status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
      detail=f"Failed to delete tag: {str(e)}",
    )


@router.get("/tags/stats")
async def get_tag_stats(current_user: JWTPayload = Depends(get_current_user)):
  """Get basic tag statistics (counts by source)."""
  try:
    from sqlalchemy import func

    with get_db_context() as db:
      query = db.query(Tag)

      if current_user.role in ["customer", "organizer"]:
        query = query.join(Meeting)
        if current_user.role == "customer":
          query = query.filter(Meeting.client_id == current_user.client_id)
        else:
          query = query.filter(Meeting.organizer_id == current_user.user_id)

      total = query.count()
      manual_count = query.filter(Tag.source == "manual").count()
      auto_count = query.filter(Tag.source == "auto").count()

      return {
        "total_tags": total,
        "manual_tags": manual_count,
        "ai_generated": auto_count,
      }

  except Exception as e:
    logger.error(f"Error getting tag stats: {str(e)}")
    raise HTTPException(
      status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
      detail=f"Failed to get tag stats: {str(e)}",
    )
