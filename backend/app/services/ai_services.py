import os
import openai
import json
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
import asyncio
import aiohttp
import base64
import mimetypes
import requests
from ..database.connection import get_db_context
from ..models.transcript import Transcript
from ..models.summary import Summary
from ..models.tag import Tag
from ..models.meeting import Meeting
from ..services.billing import billing_service

logger = logging.getLogger(__name__)


class AIServices:
    def __init__(self):
        self.gemini_api_key = os.getenv("GEMINI_API_KEY")
        self.gemini_model = os.getenv("GEMINI_MODEL")

        # Keep OpenAI temporarily for other AI features
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            self.openai_client = openai.OpenAI(api_key=api_key)
        else:
            self.openai_client = None

        self.whisper_model = "whisper-1"
        self.gpt_model = "gpt-4"
        
    
    async def transcribe_audio(self, file_path: str, meeting_id: str) -> Dict[str, Any]:
        try:
            logger.info(f"Starting Gemini transcription for meeting {meeting_id}")

            if not self.gemini_api_key or not self.gemini_model:
                return {
                    "success": False,
                    "error": "Gemini API key or model is missing"
                }

            if not os.path.isfile(file_path):
                return {
                    "success": False,
                    "error": "Recording file not found"
                }

            mime_type, _ = mimetypes.guess_type(file_path)

            if not mime_type or not mime_type.startswith("audio/"):
                extension = os.path.splitext(file_path)[1].lower()

                mime_types = {
                    ".wav": "audio/wav",
                    ".mp3": "audio/mpeg",
                    ".m4a": "audio/mp4",
                    ".mp4": "audio/mp4",
                    ".ogg": "audio/ogg",
                    ".flac": "audio/flac",
                    ".webm": "audio/webm"
                }

                mime_type = mime_types.get(extension)

            if not mime_type:
                return {
                    "success": False,
                    "error": "Unsupported audio format"
                }

            with open(file_path, "rb") as audio_file:
                audio_data = base64.b64encode(
                    audio_file.read()
                ).decode("utf-8")

            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"{self.gemini_model}:generateContent"
            )

            payload = {
                "contents": [{
                    "parts": [
                        {
                            "text": "Transcribe this audio accurately. Return only the spoken words."
                        },
                        {
                            "inline_data": {
                                "mime_type": mime_type,
                                "data": audio_data
                            }
                        }
                    ]
                }]
            }

            response = requests.post(
                url,
                headers={
                    "Content-Type": "application/json",
                    "x-goog-api-key": self.gemini_api_key
                },
                json=payload,
                timeout=300
            )

            if response.status_code != 200:
                return {
                    "success": False,
                    "error": f"Gemini API error: {response.text}"
                }

            result = response.json()

            parts = result.get("candidates", [{}])[0].get(
                "content", {}
            ).get("parts", [])

            transcript_text = " ".join(
                part.get("text", "")
                for part in parts
                if part.get("text")
            ).strip()

            if not transcript_text:
                return {
                    "success": False,
                    "error": "Gemini returned an empty transcript"
                }

            meeting_data = None

            with get_db_context() as db:
                transcript = Transcript(
                    meeting_id=meeting_id,
                    speaker_label="Speaker_1",
                    start_time=0.0,
                    end_time=0.0,
                    text=transcript_text,
                    confidence=0.0,
                    chunk_index=0
                )

                db.add(transcript)
                db.commit()

                meeting = db.query(Meeting).filter(
                    Meeting.id == meeting_id
                ).first()

                if meeting:
                    duration = 1

                    if meeting.start_time and meeting.end_time:
                        duration = max(
                            1,
                            int(
                                (meeting.end_time - meeting.start_time)
                                .total_seconds() / 60
                            )
                        )

                    meeting_data = {
                        "user_id": meeting.organizer_id,
                        "client_id": meeting.client_id,
                        "duration": duration
                    }

            if meeting_data:
                try:
                    await billing_service.track_usage(
                        user_id=meeting_data["user_id"],
                        client_id=meeting_data["client_id"],
                        usage_type="transcription",
                        quantity=meeting_data["duration"],
                        meeting_id=meeting_id,
                        metadata={
                            "action": "transcription",
                            "segments": 1,
                            "provider": "Gemini"
                        }
                    )
                except Exception as exc:
                    logger.error(f"Billing tracking failed: {exc}")

            return {
                "success": True,
                "meeting_id": meeting_id,
                "total_segments": 1,
                "full_transcript": transcript_text
            }

        except Exception as exc:
            logger.exception("Gemini transcription failed")
            return {
                "success": False,
                "error": str(exc)
            }

    

    async def generate_summary(self, meeting_id: str, style: str = "short") -> Dict[str, Any]:
        """Generate meeting summary using Gemini"""
        try:
            logger.info(f"Generating {style} summary for meeting {meeting_id}")

            if not self.gemini_api_key or not self.gemini_model:
                return {
                    "success": False,
                    "error": "Gemini API key or model is missing"
                }

            # Get meeting and transcript data
            with get_db_context() as db:
                meeting = db.query(Meeting).filter(
                    Meeting.id == meeting_id
                ).first()

                if not meeting:
                    return {
                        "success": False,
                        "error": "Meeting not found"
                    }

                transcripts = db.query(Transcript).filter(
                    Transcript.meeting_id == meeting_id
                ).order_by(Transcript.start_time).all()

                meeting_title = meeting.title
                meeting_date = meeting.start_time
                organizer_id = meeting.organizer_id
                client_id = meeting.client_id

                full_transcript = " ".join(
                    [t.text for t in transcripts]
                )

            if not full_transcript.strip():
                return {
                    "success": False,
                    "error": "No transcripts found for meeting"
                }

            # Create summary prompt
            if style == "short":
                prompt = f"""
                Provide a concise meeting summary in 2-3 paragraphs.

                Meeting Title: {meeting_title}
                Meeting Date: {meeting_date}

                Transcript:
                {full_transcript}

                Cover:
                1. Main topics discussed
                2. Key decisions made
                3. Action items
                """

            elif style == "long":
                prompt = f"""
                Provide a detailed meeting summary.

                Meeting Title: {meeting_title}
                Meeting Date: {meeting_date}

                Transcript:
                {full_transcript}

                Cover:
                1. Meeting overview and objectives
                2. Detailed discussion points
                3. Key decisions and outcomes
                4. Action items with assignees
                5. Next steps and follow-ups
                """

            else:
                prompt = f"""
                Provide a bullet-point meeting summary.

                Meeting Title: {meeting_title}
                Meeting Date: {meeting_date}

                Transcript:
                {full_transcript}

                Include:
                - Main topics
                - Key decisions
                - Action items
                - Next steps
                """

            # Generate summary using Gemini
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"{self.gemini_model}:generateContent"
            )

            payload = {
                "contents": [{
                    "parts": [{
                        "text": prompt
                    }]
                }]
            }

            response = requests.post(
                url,
                headers={
                    "Content-Type": "application/json",
                    "x-goog-api-key": self.gemini_api_key
                },
                json=payload,
                timeout=300
            )

            if response.status_code != 200:
                return {
                    "success": False,
                    "error": f"Gemini API error: {response.text}"
                }

            result = response.json()

            summary_text = " ".join(
                part.get("text", "")
                for part in result.get(
                    "candidates", [{}]
                )[0].get("content", {}).get("parts", [])
                if part.get("text")
            ).strip()

            if not summary_text:
                return {
                    "success": False,
                    "error": "Gemini returned an empty summary"
                }

            # Save summary to database
            with get_db_context() as db:
                summary = Summary(
                    meeting_id=meeting_id,
                    model_version=self.gemini_model,
                    summary_short=summary_text if style == "short" else None,
                    summary_long=summary_text if style == "long" else None
                )

                db.add(summary)
                db.commit()
                db.refresh(summary)
                summary_id = summary.id

            # Track usage for billing
            try:
                await billing_service.track_usage(
                    user_id=organizer_id,
                    client_id=client_id,
                    usage_type="summary",
                    quantity=1,
                    meeting_id=meeting_id,
                    metadata={
                        "action": "summary_generation",
                        "style": style,
                        "summary_id": summary_id
                    }
                )
            except Exception as exc:
                logger.error(
                    f"Failed to track summary usage: {exc}"
                )

            logger.info(f"Summary generated for meeting {meeting_id}")

            return {
                "success": True,
                "meeting_id": meeting_id,
                "summary_type": style,
                "summary": summary_text,
                "summary_id": summary_id
            }

        except Exception as exc:
            logger.exception(f"Error generating summary: {exc}")
            return {
                "success": False,
                "error": str(exc)
            }


    
    async def extract_action_items(self, meeting_id: str) -> Dict[str, Any]:
        """Extract action items from meeting transcript"""
        try:
            logger.info(f"Extracting action items for meeting {meeting_id}")
            
            if not self.openai_client:
                return {
                    "success": False,
                    "error": "OpenAI API key not configured. Please set OPENAI_API_KEY environment variable."
                }
            
            # Get transcript data
            with get_db_context() as db:
                transcripts = db.query(Transcript).filter(
                    Transcript.meeting_id == meeting_id
                ).order_by(Transcript.start_time).all()
            
            if not transcripts:
                return {"success": False, "error": "No transcripts found for meeting"}
            
            # Combine transcript text
            full_transcript = " ".join([t.text for t in transcripts])
            
            # Create action items extraction prompt
            prompt = f"""
            Extract action items from this meeting transcript. For each action item, identify:
            1. The task description
            2. The assignee (if mentioned)
            3. The due date (if mentioned)
            4. Priority level (high/medium/low)
            
            Transcript:
            {full_transcript}
            
            Format the response as JSON with this structure:
            {{
                "action_items": [
                    {{
                        "task": "Task description",
                        "assignee": "Person name or 'TBD'",
                        "due_date": "Date or 'TBD'",
                        "priority": "high/medium/low",
                        "context": "Brief context from the meeting"
                    }}
                ]
            }}
            """
            
            # Generate action items using GPT
            response = self.openai_client.chat.completions.create(
                model=self.gpt_model,
                messages=[
                    {"role": "system", "content": "You are an expert at extracting action items from meeting transcripts. Be precise and identify only clear action items."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=800,
                temperature=0.2
            )
            
            action_items_text = response.choices[0].message.content
            
            # Parse JSON response
            try:
                action_items_data = json.loads(action_items_text)
                action_items = action_items_data.get("action_items", [])
            except json.JSONDecodeError:
                # Fallback if JSON parsing fails
                action_items = [{"task": action_items_text, "assignee": "TBD", "due_date": "TBD", "priority": "medium", "context": ""}]
            
            logger.info(f"Extracted {len(action_items)} action items for meeting {meeting_id}")
            return {
                "success": True,
                "meeting_id": meeting_id,
                "action_items": action_items,
                "total_items": len(action_items)
            }
            
        except Exception as e:
            logger.error(f"Error extracting action items: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    
    async def generate_automatic_tags(self, meeting_id: str) -> Dict[str, Any]:
        """Generate automatic tags for meeting using Gemini AI"""
        try:
            logger.info(f"Generating automatic tags for meeting {meeting_id}")

            if not self.gemini_api_key or not self.gemini_model:
                return {
                    "success": False,
                    "error": "Gemini API key or model is not configured."
                }

            # Get meeting and transcript data
            with get_db_context() as db:
                meeting = db.query(Meeting).filter(
                    Meeting.id == meeting_id
                ).first()

                if not meeting:
                    return {
                        "success": False,
                        "error": "Meeting not found"
                    }

                meeting_title = meeting.title

                transcripts = db.query(Transcript).filter(
                    Transcript.meeting_id == meeting_id
                ).order_by(Transcript.start_time).all()

                full_transcript = " ".join(
                    [t.text for t in transcripts]
                )

            if not full_transcript.strip():
                return {
                    "success": False,
                    "error": "No transcript text found for meeting"
                }

            prompt = f"""
            Analyze this meeting transcript and generate relevant tags.

            Consider:
            1. Industry topics
            2. Meeting type
            3. Key themes and concepts
            4. Technologies mentioned
            5. Business areas discussed

            Meeting Title: {meeting_title}

            Transcript: {full_transcript}

            Generate 5-10 relevant tags with confidence scores from 0 to 1.

            Return ONLY valid JSON in this format:
            {{
                "tags": [
                    {{"name": "tag_name", "confidence": 0.95, "category": "industry"}},
                    {{"name": "tag_name", "confidence": 0.87, "category": "technology"}}
                ]
            }}
            """

            # Generate tags using Gemini
            url = (
                "https://generativelanguage.googleapis.com/v1beta/"
                f"models/{self.gemini_model}:generateContent"
            )

            response = requests.post(
                url,
                headers={
                    "x-goog-api-key": self.gemini_api_key,
                    "Content-Type": "application/json"
                },
                json={
                    "contents": [
                        {
                            "parts": [
                                {"text": prompt}
                            ]
                        }
                    ],
                    "generationConfig": {
                        "temperature": 0.3,
                        "maxOutputTokens": 500,
                        "responseMimeType": "application/json"
                    }
                },
                timeout=60
            )

            response.raise_for_status()
            result = response.json()

            tags_text = (
                result["candidates"][0]["content"]["parts"][0]["text"]
            )

            tags_data = json.loads(tags_text)
            tags = tags_data.get("tags", [])

            if not isinstance(tags, list):
                raise ValueError("Gemini returned an invalid tags format")

            # Validate and clean tags
            valid_tags = []

            for tag_data in tags:
                if not isinstance(tag_data, dict) or not tag_data.get("name"):
                    continue

                try:
                    confidence = float(tag_data.get("confidence", 0.5))
                except (TypeError, ValueError):
                    confidence = 0.5

                valid_tags.append({
                    "name": str(tag_data["name"]).strip(),
                    "confidence": max(0.0, min(1.0, confidence)),
                    "category": str(tag_data.get("category", "general"))
                })

            tags = valid_tags

            # Save tags to database
            with get_db_context() as db:
                for tag_data in tags:
                    tag = Tag(
                        meeting_id=meeting_id,
                        tag_name=tag_data["name"],
                        score=tag_data["confidence"],
                        source="auto",
                        created_by=None
                    )
                    db.add(tag)

                db.commit()

            logger.info(
                f"Generated {len(tags)} automatic tags for meeting {meeting_id}"
            )

            return {
                "success": True,
                "meeting_id": meeting_id,
                "tags": tags,
                "total_tags": len(tags)
            }

        except Exception as exc:
            logger.exception(
                f"Error generating automatic tags: {str(exc)}"
            )
            return {
                "success": False,
                "error": str(exc)
            }

    
    async def semantic_search(self, query: str, user_id: str, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """Perform semantic search across meetings"""
        try:
            logger.info(f"Performing semantic search for user {user_id}: {query}")
            
            # Get user's accessible meetings
            with get_db_context() as db:
                from ..models.user import User
                user = db.query(User).filter(User.id == user_id).first()
                if not user:
                    return {"success": False, "error": "User not found"}
                
                # Build query based on user role
                meetings_query = db.query(Meeting)
                if user.role == "customer":
                    meetings_query = meetings_query.filter(Meeting.client_id == user.client_id)
                elif user.role == "organizer":
                    meetings_query = meetings_query.filter(Meeting.organizer_id == user_id)
                # Admin can see all meetings
                
                # Apply filters
                if filters:
                    if filters.get("date_from"):
                        meetings_query = meetings_query.filter(Meeting.start_time >= filters["date_from"])
                    if filters.get("date_to"):
                        meetings_query = meetings_query.filter(Meeting.start_time <= filters["date_to"])
                    if filters.get("tags"):
                        # Join with tags table
                        meetings_query = meetings_query.join(Tag).filter(Tag.name.in_(filters["tags"]))
                
                meetings = meetings_query.all()
            
            if not meetings:
                return {
                    "success": True,
                    "query": query,
                    "results": [],
                    "total_results": 0
                }
            
            # For now, return basic search results
            # In production, this would use vector embeddings for semantic search
            results = []
            for meeting in meetings:
                # Simple text matching for now
                if query.lower() in meeting.title.lower() or (meeting.description and query.lower() in meeting.description.lower()):
                    results.append({
                        "meeting_id": meeting.id,
                        "title": meeting.title,
                        "description": meeting.description,
                        "start_time": meeting.start_time.isoformat(),
                        "relevance_score": 0.8  # Placeholder
                    })
            
            logger.info(f"Found {len(results)} results for query: {query}")
            return {
                "success": True,
                "query": query,
                "results": results,
                "total_results": len(results)
            }
            
        except Exception as e:
            logger.error(f"Error performing semantic search: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def generate_embedding(self, text: str) -> Dict[str, Any]:
        """Generate embedding for text using OpenAI"""
        try:
            # Mock implementation for testing
            # In production, use actual OpenAI embedding API
            import random
            embedding = [random.random() for _ in range(1536)]  # OpenAI ada-002 dimension
            
            return {
                "success": True,
                "embedding": embedding,
                "dimension": len(embedding)
            }
            
        except Exception as e:
            logger.error(f"Error generating embedding: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def generate_text_completion(self, prompt: str) -> Dict[str, Any]:
        """Generate text completion using OpenAI"""
        try:
            # Mock implementation for testing
            # In production, use actual OpenAI completion API
            response_text = f"Mock response for prompt: {prompt[:100]}..."
            
            return {
                "success": True,
                "text": response_text
            }
            
        except Exception as e:
            logger.error(f"Error generating text completion: {str(e)}")
            return {"success": False, "error": str(e)}
    
    
    async def chat_about_meeting(
        self,
        meeting_id: str,
        user_message: str,
        conversation_history: List[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """Chat about a meeting using Gemini AI"""

        try:
            logger.info(f"Chatting about meeting {meeting_id}")

            if not self.gemini_api_key or not self.gemini_model:
                return {
                    "success": False,
                    "error": "Gemini API key or model is not configured."
                }

            # Get meeting, transcript and summary
            with get_db_context() as db:
                meeting = db.query(Meeting).filter(
                    Meeting.id == meeting_id
                ).first()

                if not meeting:
                    return {
                        "success": False,
                        "error": "Meeting not found"
                    }

                meeting_title = meeting.title
                meeting_date = meeting.start_time
                meeting_description = meeting.description
                organizer_id = meeting.organizer_id
                client_id = meeting.client_id

                transcripts = db.query(Transcript).filter(
                    Transcript.meeting_id == meeting_id
                ).order_by(Transcript.start_time).all()

                summaries = db.query(Summary).filter(
                    Summary.meeting_id == meeting_id
                ).order_by(Summary.created_at.desc()).all()

                transcript_parts = []

                for t in transcripts:
                    speaker = t.speaker_label or "Speaker"
                    transcript_parts.append(
                        f"[{speaker}]: {t.text}"
                    )

                full_transcript = "\n".join(transcript_parts)

                latest_summary = summaries[0] if summaries else None

                summary_text = ""

                if latest_summary:
                    summary_text = (
                        latest_summary.summary_short or
                        latest_summary.summary_long or ""
                    )

            if not full_transcript.strip():
                return {
                    "success": False,
                    "error": "No transcripts found. Please transcribe the meeting first."
                }

            # Limit transcript length
            if len(full_transcript) > 10000:
                full_transcript = full_transcript[-10000:]

            # Build meeting context
            system_prompt = f"""
You are an intelligent AI meeting assistant.

Answer the user's questions using only the meeting information below.

Meeting Title: {meeting_title}
Meeting Date: {meeting_date}
Meeting Description: {meeting_description or 'No description available'}

Meeting Summary:
{summary_text or 'No summary available'}

Meeting Transcript:
{full_transcript}

Instructions:
1. Answer clearly and accurately.
2. Use the transcript as your primary source.
3. Identify decisions and action items when asked.
4. Do not invent information.
5. If information is unavailable, clearly say so.
"""

            # Add conversation history
            conversation_text = ""

            if conversation_history:
                for msg in conversation_history:
                    if msg.get("role") in ["user", "assistant"]:
                        role = msg["role"].upper()
                        content = msg.get("content", "")

                        if content:
                            conversation_text += (
                                f"\n{role}: {content}"
                            )

            # Create Gemini prompt
            prompt = f"""
{system_prompt}

Previous Conversation:
{conversation_text or 'No previous conversation.'}

Current User Question:
{user_message}

Provide a helpful answer:
"""

            # Gemini API request
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"{self.gemini_model}:generateContent"
            )

            response = requests.post(
                url,
                headers={
                    "Content-Type": "application/json",
                    "x-goog-api-key": self.gemini_api_key
                },
                json={
                    "contents": [
                        {
                            "parts": [
                                {"text": prompt}
                            ]
                        }
                    ],
                    "generationConfig": {
                        "temperature": 0.7,
                        "maxOutputTokens": 1000
                    }
                },
                timeout=120
            )

            response.raise_for_status()

            result = response.json()

            ai_response = " ".join(
                part.get("text", "")
                for part in result.get(
                    "candidates", [{}]
                )[0].get(
                    "content", {}
                ).get("parts", [])
                if part.get("text")
            ).strip()

            if not ai_response:
                return {
                    "success": False,
                    "error": "Gemini returned an empty response."
                }

            # Track usage for billing
            try:
                await billing_service.track_usage(
                    user_id=organizer_id,
                    client_id=client_id,
                    usage_type="chat",
                    quantity=1,
                    meeting_id=meeting_id,
                    metadata={
                        "action": "meeting_chat",
                        "message_length": len(user_message),
                        "provider": "Gemini"
                    }
                )
            except Exception as exc:
                logger.error(
                    f"Failed to track chat usage: {exc}"
                )

            logger.info(
                f"Gemini chat response generated for meeting {meeting_id}"
            )

            return {
                "success": True,
                "meeting_id": meeting_id,
                "response": ai_response
            }

        except Exception as exc:
            logger.exception("Error chatting about meeting")
            return {
                "success": False,
                "error": str(exc)
            }


# Global instance
ai_services = AIServices()
