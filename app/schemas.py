from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime
from app.models import ContentType, ModerationStatus, ClassificationType, NotificationChannel, NotificationStatus

# Request schemas
class TextModerationRequest(BaseModel):
    email: EmailStr
    text: str = Field(..., min_length=1, max_length=10000)


# Response schemas
class ModerationResultResponse(BaseModel):
    id: int
    classification: ClassificationType
    confidence: float
    reasoning: Optional[str]
    created_at: datetime

class ModerationRequestResponse(BaseModel):
    id: int
    content_type: ContentType
    status: ModerationStatus
    user_email: str
    created_at: datetime
    results: List[ModerationResultResponse] = []

class NotificationLogResponse(BaseModel):
    id: int
    channel: NotificationChannel
    status: NotificationStatus
    sent_at: Optional[datetime]
    error_message: Optional[str]

class AnalyticsSummary(BaseModel):
    user_email: str
    total_requests: int
    safe_content: int
    inappropriate_content: int
    toxic_content: int
    spam_content: int
    harassment_content: int
    average_confidence: float
    recent_requests: List[ModerationRequestResponse]

# Internal schemas
class LLMAnalysisResult(BaseModel):
    classification: ClassificationType
    confidence: float
    reasoning: str
    raw_response: str

class NotificationData(BaseModel):
    user_email: str
    content_type: ContentType
    classification: ClassificationType
    confidence: float
    reasoning: Optional[str]
