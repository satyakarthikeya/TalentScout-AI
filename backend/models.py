"""Data models for TalentScout AI application."""
from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional, Dict
from enum import Enum
from datetime import datetime


class ConversationStage(str, Enum):
    """Enum for conversation stages."""
    GREETING = "greeting"
    COLLECT_INFO = "collect_info"
    TECHNICAL_ASSESSMENT = "technical_assessment"
    CLOSING = "closing"


class CandidateInfo(BaseModel):
    """Collected candidate information (in-memory only)."""
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    experience_years: Optional[int] = None
    position: Optional[str] = None
    location: Optional[str] = None
    tech_stack: Optional[List[str]] = None


class MessageRequest(BaseModel):
    """User message to chatbot."""
    message: str


class MessageResponse(BaseModel):
    """Bot response."""
    response: str
    stage: ConversationStage
    candidate_info: Dict
    session_id: str


class SessionCreate(BaseModel):
    """Start new session."""
    job_title: Optional[str] = "Software Developer"


class SessionResponse(BaseModel):
    """Session creation response."""
    session_id: str
    stage: ConversationStage
    candidate_info: Dict
    greeting: str


class SessionData(BaseModel):
    """Full session state."""
    session_id: str
    created_at: str
    stage: ConversationStage
    candidate_info: CandidateInfo
    messages: List[Dict]


class SessionCloseResponse(BaseModel):
    """Session close response."""
    status: str
    session_id: str
    message: str
