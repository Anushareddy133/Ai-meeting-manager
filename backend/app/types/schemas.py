from pydantic import BaseModel, EmailStr
from typing import Optional, List, Union, Any
from datetime import datetime, date
from enum import Enum

class UserRole(str, Enum):
    CUSTOMER = "customer"
    ORGANIZER = "organizer"
    ADMIN = "admin"

class MeetingStatus(str, Enum):
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class TagSource(str, Enum):
    MANUAL = "manual"
    AUTO = "auto"

class InvoiceStatus(str, Enum):
    PENDING = "pending"
    PAID = "paid"
    OVERDUE = "overdue"

# Base schemas
class UserBase(BaseModel):
    name: str
    email: EmailStr
    role: UserRole
    client_id: Optional[str] = None

class UserCreate(UserBase):
    password: str

class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    password: Optional[str] = None

class User(UserBase):
    id: str
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class ClientBase(BaseModel):
    name: str
    contact_email: EmailStr
    billing_info: Optional[dict] = None

class ClientCreate(ClientBase):
    pass

class ClientUpdate(BaseModel):
    name: Optional[str] = None
    contact_email: Optional[EmailStr] = None
    billing_info: Optional[dict] = None

class Client(ClientBase):
    id: str
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class MeetingBase(BaseModel):
    title: str
    description: Optional[str] = None
    start_time: datetime
    end_time: datetime
    organizer_id: str
    client_id: str
    platform_link: Optional[str] = None

class MeetingCreate(MeetingBase):
    organizer_id: str
    participants: List[dict] = []
    create_zoom_meeting: Optional[bool] = False  # Option to create Zoom meeting

class MeetingUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    platform_link: Optional[str] = None
    status: Optional[MeetingStatus] = None

class Meeting(MeetingBase):
    id: str
    status: MeetingStatus
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class ParticipantBase(BaseModel):
    name: str
    email: Optional[str] = None
    is_speaker: bool = False

class ParticipantCreate(ParticipantBase):
    pass

class ParticipantUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    is_speaker: Optional[bool] = None
    duration_seconds: Optional[int] = None

class Participant(ParticipantBase):
    id: str
    meeting_id: str
    duration_seconds: int
    created_at: datetime
    
    class Config:
        from_attributes = True

class RecordingBase(BaseModel):
    meeting_id: str
    s3_url: Optional[str] = None
    local_path: Optional[str] = None
    duration_seconds: Optional[int] = None
    file_size_bytes: Optional[int] = None

class RecordingCreate(RecordingBase):
    pass

class Recording(RecordingBase):
    id: str
    uploaded_at: datetime
    processed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class TranscriptBase(BaseModel):
    meeting_id: str
    speaker_label: Optional[str] = None
    start_time: float
    end_time: float
    text: str
    confidence: Optional[float] = None
    chunk_index: int

class TranscriptCreate(TranscriptBase):
    pass

class Transcript(TranscriptBase):
    id: str
    created_at: datetime
    
    class Config:
        from_attributes = True

class ActionItem(BaseModel):
    id: str
    text: str
    assignee: Optional[str] = None
    due_date: Optional[str] = None
    completed: bool = False

class SummaryBase(BaseModel):
    meeting_id: str
    model_version: str
    summary_short: Optional[str] = None
    summary_long: Optional[str] = None
    action_items: Optional[Union[List[ActionItem], str, List[str]]] = None
    
    model_config = {"protected_namespaces": ()}

class SummaryCreate(SummaryBase):
    pass

class Summary(SummaryBase):
    id: str
    created_at: datetime
    
    class Config:
        from_attributes = True
        protected_namespaces = ()

class TagBase(BaseModel):
    meeting_id: str
    tag_name: str
    score: float = 1.0
    source: TagSource
    created_by: Optional[str] = None

class TagCreate(TagBase):
    pass

class Tag(TagBase):
    id: str
    created_at: datetime
    
    class Config:
        from_attributes = True

class InvoiceBase(BaseModel):
    client_id: str
    period_start: date
    period_end: date
    amount: float
    status: InvoiceStatus = InvoiceStatus.PENDING

class InvoiceCreate(InvoiceBase):
    pass

class Invoice(InvoiceBase):
    id: str
    created_at: datetime
    paid_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class AuditLogBase(BaseModel):
    user_id: Optional[str] = None
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    metadata: Optional[dict] = None

class AuditLogCreate(AuditLogBase):
    pass

class AuditLog(AuditLogBase):
    id: str
    timestamp: datetime
    
    class Config:
        from_attributes = True

# Request/Response schemas
class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class RegisterRequest(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: UserRole
    client_id: Optional[str] = None

class LoginResponse(BaseModel):
    token: str
    user: User

class SearchRequest(BaseModel):
    query: str
    client_id: Optional[str] = None
    from_date: Optional[datetime] = None
    to_date: Optional[datetime] = None
    top_k: Optional[int] = 10

class ReportRequest(BaseModel):
    filters: dict
    format: str  # 'pdf' or 'csv'

class JWTPayload(BaseModel):
    user_id: str
    email: str
    role: str
    client_id: Optional[str] = None
    iat: int
    exp: int
