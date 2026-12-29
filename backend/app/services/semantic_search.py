import os
import json
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from ..database.connection import get_db_context
from ..models.meeting import Meeting
from ..models.transcript import Transcript
from ..models.summary import Summary
from ..models.tag import Tag
from ..models.user import User
from ..models.client import Client
from ..services.ai_services import ai_services
import logging

logger = logging.getLogger(__name__)

class SemanticSearchService:
    def __init__(self):
        self.embedding_model = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-ada-002")
        self.vector_dimension = 1536  # OpenAI ada-002 embedding dimension
        self.similarity_threshold = 0.7  # Minimum similarity score for results
        
    async def create_meeting_embedding(
        self,
        meeting_id: str,
        text_content: str
    ) -> Dict[str, Any]:
        """Create and store embedding for meeting content"""
        try:
            with get_db_context() as db:
                # Generate embedding using OpenAI
                embedding = await self._generate_embedding(text_content)
                
                # Store embedding in meeting metadata (in production, use vector DB)
                meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
                if meeting:
                    # Store as JSON in a metadata field (simplified approach)
                    metadata = json.loads(meeting.metadata_json or "{}")
                    metadata["embedding"] = embedding.tolist()
                    metadata["embedding_created_at"] = datetime.utcnow().isoformat()
                    meeting.metadata_json = json.dumps(metadata)
                    db.commit()
                    
                    return {
                        "success": True,
                        "meeting_id": meeting_id,
                        "embedding_dimension": len(embedding),
                        "created_at": metadata["embedding_created_at"]
                    }
                else:
                    return {"success": False, "error": "Meeting not found"}
                    
        except Exception as e:
            logger.error(f"Error creating meeting embedding: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def search_meetings_semantic(
        self,
        query: str,
        user_id: str,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 10
    ) -> Dict[str, Any]:
        """Search meetings using semantic similarity"""
        try:
            # Generate query embedding
            query_embedding = await self._generate_embedding(query)
            
            with get_db_context() as db:
                # Get user's accessible meetings
                user = db.query(User).filter(User.id == user_id).first()
                if not user:
                    return {"success": False, "error": "User not found"}
                
                # Build base query
                if user.role == "admin":
                    meetings_query = db.query(Meeting)
                elif user.role == "organizer":
                    meetings_query = db.query(Meeting).filter(Meeting.organizer_id == user_id)
                else:  # customer
                    meetings_query = db.query(Meeting).filter(Meeting.client_id == user.client_id)
                
                # Apply filters
                if filters:
                    if filters.get("date_from"):
                        meetings_query = meetings_query.filter(Meeting.start_time >= filters["date_from"])
                    if filters.get("date_to"):
                        meetings_query = meetings_query.filter(Meeting.start_time <= filters["date_to"])
                    if filters.get("status"):
                        meetings_query = meetings_query.filter(Meeting.status == filters["status"])
                    if filters.get("tags"):
                        tag_list = filters["tags"]
                        meetings_query = meetings_query.join(Tag).filter(Tag.name.in_(tag_list))
                
                meetings = meetings_query.all()
                
                # Calculate similarities
                results = []
                for meeting in meetings:
                    similarity = await self._calculate_similarity(meeting, query_embedding)
                    if similarity >= self.similarity_threshold:
                        results.append({
                            "meeting": meeting,
                            "similarity": similarity
                        })
                
                # Sort by similarity
                results.sort(key=lambda x: x["similarity"], reverse=True)
                
                # Format results
                formatted_results = []
                for result in results[:limit]:
                    meeting = result["meeting"]
                    formatted_results.append({
                        "meeting_id": meeting.id,
                        "title": meeting.title,
                        "description": meeting.description,
                        "start_time": meeting.start_time.isoformat() if meeting.start_time else None,
                        "end_time": meeting.end_time.isoformat() if meeting.end_time else None,
                        "status": meeting.status,
                        "similarity_score": round(result["similarity"], 3),
                        "organizer_id": meeting.organizer_id,
                        "client_id": meeting.client_id
                    })
                
                return {
                    "success": True,
                    "query": query,
                    "results": formatted_results,
                    "total_results": len(formatted_results),
                    "filters_applied": filters or {}
                }
                
        except Exception as e:
            logger.error(f"Error in semantic search: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def natural_language_query(
        self,
        query: str,
        user_id: str
    ) -> Dict[str, Any]:
        """Process natural language queries and convert to structured search"""
        try:
            # Use AI to parse natural language query
            parsed_query = await self._parse_natural_language_query(query)
            
            if not parsed_query["success"]:
                return parsed_query
            
            # Extract search parameters
            search_params = parsed_query["search_params"]
            filters = search_params.get("filters", {})
            
            # Perform semantic search
            results = await self.search_meetings_semantic(
                query=search_params["search_text"],
                user_id=user_id,
                filters=filters,
                limit=search_params.get("limit", 10)
            )
            
            if results["success"]:
                # Add AI-generated insights
                insights = await self._generate_search_insights(query, results["results"])
                results["insights"] = insights
            
            return results
            
        except Exception as e:
            logger.error(f"Error processing natural language query: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def get_similar_meetings(
        self,
        meeting_id: str,
        limit: int = 5
    ) -> Dict[str, Any]:
        """Find meetings similar to a given meeting"""
        try:
            with get_db_context() as db:
                meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
                if not meeting:
                    return {"success": False, "error": "Meeting not found"}
                
                # Get meeting content for embedding
                content = await self._get_meeting_content(meeting)
                if not content:
                    return {"success": False, "error": "No content found for meeting"}
                
                # Create embedding for the meeting
                meeting_embedding = await self._generate_embedding(content)
                
                # Find similar meetings
                similar_meetings = []
                all_meetings = db.query(Meeting).filter(Meeting.id != meeting_id).all()
                
                for other_meeting in all_meetings:
                    similarity = await self._calculate_similarity(other_meeting, meeting_embedding)
                    if similarity >= self.similarity_threshold:
                        similar_meetings.append({
                            "meeting": other_meeting,
                            "similarity": similarity
                        })
                
                # Sort by similarity
                similar_meetings.sort(key=lambda x: x["similarity"], reverse=True)
                
                # Format results
                formatted_results = []
                for result in similar_meetings[:limit]:
                    meeting = result["meeting"]
                    formatted_results.append({
                        "meeting_id": meeting.id,
                        "title": meeting.title,
                        "description": meeting.description,
                        "start_time": meeting.start_time.isoformat() if meeting.start_time else None,
                        "similarity_score": round(result["similarity"], 3)
                    })
                
                return {
                    "success": True,
                    "reference_meeting_id": meeting_id,
                    "similar_meetings": formatted_results,
                    "total_found": len(formatted_results)
                }
                
        except Exception as e:
            logger.error(f"Error finding similar meetings: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def _generate_embedding(self, text: str) -> np.ndarray:
        """Generate embedding for text using OpenAI"""
        try:
            # Use AI services to generate embedding
            response = await ai_services.generate_embedding(text)
            if response["success"]:
                return np.array(response["embedding"])
            else:
                raise Exception(f"Failed to generate embedding: {response['error']}")
        except Exception as e:
            logger.error(f"Error generating embedding: {str(e)}")
            # Return random embedding as fallback
            return np.random.rand(self.vector_dimension)
    
    async def _calculate_similarity(
        self,
        meeting: Meeting,
        query_embedding: np.ndarray
    ) -> float:
        """Calculate cosine similarity between query and meeting"""
        try:
            # Get meeting embedding
            metadata = json.loads(meeting.metadata_json or "{}")
            meeting_embedding = metadata.get("embedding")
            
            if not meeting_embedding:
                # Generate embedding on the fly
                content = await self._get_meeting_content(meeting)
                if content:
                    meeting_embedding = await self._generate_embedding(content)
                    # Store for future use
                    metadata["embedding"] = meeting_embedding.tolist()
                    meeting.metadata_json = json.dumps(metadata)
                    with get_db_context() as db:
                        db.commit()
                else:
                    return 0.0
            else:
                meeting_embedding = np.array(meeting_embedding)
            
            # Calculate cosine similarity
            dot_product = np.dot(query_embedding, meeting_embedding)
            norm_query = np.linalg.norm(query_embedding)
            norm_meeting = np.linalg.norm(meeting_embedding)
            
            if norm_query == 0 or norm_meeting == 0:
                return 0.0
            
            similarity = dot_product / (norm_query * norm_meeting)
            return float(similarity)
            
        except Exception as e:
            logger.error(f"Error calculating similarity: {str(e)}")
            return 0.0
    
    async def _get_meeting_content(self, meeting: Meeting) -> str:
        """Extract text content from meeting for embedding"""
        try:
            content_parts = []
            
            # Add meeting title and description
            if meeting.title:
                content_parts.append(meeting.title)
            if meeting.description:
                content_parts.append(meeting.description)
            
            # Add transcript content
            with get_db_context() as db:
                transcripts = db.query(Transcript).filter(Transcript.meeting_id == meeting.id).all()
                if transcripts:
                    transcript_text = " ".join([t.text for t in transcripts if t.text])
                    content_parts.append(transcript_text)
                
                # Add summary content
                summaries = db.query(Summary).filter(Summary.meeting_id == meeting.id).order_by(Summary.created_at.desc()).all()
                if summaries:
                    # Use the most recent summary
                    latest_summary = summaries[0]
                    summary_texts = []
                    if latest_summary.summary_short:
                        summary_texts.append(latest_summary.summary_short)
                    if latest_summary.summary_long:
                        summary_texts.append(latest_summary.summary_long)
                    if summary_texts:
                        content_parts.append(" ".join(summary_texts))
                
                # Add tags
                tags = db.query(Tag).filter(Tag.meeting_id == meeting.id).all()
                if tags:
                    tag_text = " ".join([t.tag_name for t in tags if t.tag_name])
                    content_parts.append(tag_text)
            
            return " ".join(content_parts)
            
        except Exception as e:
            logger.error(f"Error getting meeting content: {str(e)}")
            return ""
    
    async def _parse_natural_language_query(self, query: str) -> Dict[str, Any]:
        """Parse natural language query into structured search parameters"""
        try:
            # Use AI to parse the query
            prompt = f"""
            Parse this natural language query into structured search parameters:
            Query: "{query}"
            
            Extract:
            1. Search text (main search terms)
            2. Date filters (date_from, date_to)
            3. Status filters (scheduled, completed, etc.)
            4. Tag filters
            5. Limit (number of results)
            
            Return as JSON format:
            {{
                "search_text": "main search terms",
                "filters": {{
                    "date_from": "YYYY-MM-DD" or null,
                    "date_to": "YYYY-MM-DD" or null,
                    "status": "status" or null,
                    "tags": ["tag1", "tag2"] or null
                }},
                "limit": number
            }}
            """
            
            # Use AI services to parse
            response = await ai_services.generate_text_completion(prompt)
            if response["success"]:
                try:
                    parsed = json.loads(response["text"])
                    return {
                        "success": True,
                        "search_params": parsed
                    }
                except json.JSONDecodeError:
                    # Fallback parsing
                    return {
                        "success": True,
                        "search_params": {
                            "search_text": query,
                            "filters": {},
                            "limit": 10
                        }
                    }
            else:
                return {
                    "success": False,
                    "error": "Failed to parse natural language query"
                }
                
        except Exception as e:
            logger.error(f"Error parsing natural language query: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _generate_search_insights(
        self,
        query: str,
        results: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate AI insights about search results"""
        try:
            if not results:
                return {
                    "summary": "No meetings found matching your query",
                    "suggestions": ["Try different keywords", "Check date filters", "Verify meeting status"]
                }
            
            # Analyze results
            total_results = len(results)
            avg_similarity = sum(r["similarity_score"] for r in results) / total_results
            
            # Generate insights using AI
            insights_prompt = f"""
            Analyze these meeting search results and provide insights:
            Query: "{query}"
            Results: {json.dumps(results[:5], indent=2)}
            
            Provide:
            1. Summary of what was found
            2. Key themes or patterns
            3. Suggestions for refining the search
            """
            
            response = await ai_services.generate_text_completion(insights_prompt)
            if response["success"]:
                return {
                    "summary": f"Found {total_results} meetings with average relevance {avg_similarity:.2f}",
                    "ai_insights": response["text"],
                    "total_results": total_results,
                    "average_similarity": round(avg_similarity, 3)
                }
            else:
                return {
                    "summary": f"Found {total_results} meetings with average relevance {avg_similarity:.2f}",
                    "total_results": total_results,
                    "average_similarity": round(avg_similarity, 3)
                }
                
        except Exception as e:
            logger.error(f"Error generating search insights: {str(e)}")
            return {
                "summary": f"Found {len(results)} meetings",
                "error": "Could not generate insights"
            }

# Global instance
semantic_search_service = SemanticSearchService()
