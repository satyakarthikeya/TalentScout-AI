"""FastAPI main application."""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from typing import Dict
import uuid
from datetime import datetime, timezone
from pathlib import Path
import sys

# Add parent directory to path for imports when running from backend/
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.models import (
    MessageRequest, 
    MessageResponse, 
    SessionCreate, 
    SessionResponse,
    SessionData,
    SessionCloseResponse,
    ConversationStage,
    CandidateInfo
)
from backend.services.candidate_service import CandidateService
from backend.services.storage_service import StorageService
from backend.prompts import get_greeting_message

# Determine paths relative to project root
BASE_DIR = Path(__file__).resolve().parent.parent  # Go up from backend/ to project root
FRONTEND_DIR = BASE_DIR / "frontend"
FRONTEND_INDEX = FRONTEND_DIR / "index.html"

# Initialize FastAPI app
app = FastAPI(
    title="TalentScout API",
    version="1.0.0",
    description="AI-powered hiring assistant API"
)

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
candidate_service = CandidateService()
storage_service = StorageService()

# In-memory session storage (in production, use Redis or database)
sessions: Dict[str, Dict] = {}


# Serve static frontend files
if FRONTEND_DIR.exists():
    try:
        app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")
    except RuntimeError:
        pass  # Ignore if already mounted


@app.get("/")
async def root():
    """Serve frontend HTML."""
    if FRONTEND_INDEX.exists():
        return FileResponse(str(FRONTEND_INDEX))
    else:
        return {
            "message": "TalentScout API is running. Frontend not found.",
            "note": "API endpoints are available at /api/*",
            "health": "/api/health",
            "docs": "/docs"
        }


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "ok",
        "service": "TalentScout AI",
        "version": "1.0.0"
    }


@app.post("/api/sessions", response_model=SessionResponse)
async def create_session(session_data: SessionCreate):
    """
    Start new screening session.
    
    Returns:
        SessionResponse with session_id, stage, and greeting
    """
    # Generate unique session ID
    session_id = str(uuid.uuid4())[:12]
    
    # Initialize session
    sessions[session_id] = {
        "session_id": session_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "stage": ConversationStage.GREETING,
        "candidate_info": {
            "name": None,
            "email": None,
            "phone": None,
            "experience_years": None,
            "position": session_data.job_title if session_data.job_title else None,
            "location": None,
            "tech_stack": None
        },
        "messages": []
    }
    
    greeting = get_greeting_message()
    
    return SessionResponse(
        session_id=session_id,
        stage=ConversationStage.GREETING,
        candidate_info=sessions[session_id]["candidate_info"],
        greeting=greeting
    )


@app.post("/api/sessions/{session_id}/message", response_model=MessageResponse)
async def send_message(session_id: str, message_request: MessageRequest):
    """
    Send message and get response.
    
    Args:
        session_id: Unique session identifier
        message_request: User message
        
    Returns:
        MessageResponse with bot response, stage, and candidate info
    """
    # Check if session exists
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = sessions[session_id]
    
    # Check if session is already closed
    if session["stage"] == ConversationStage.CLOSING:
        return MessageResponse(
            response="This session has ended. Please start a new session.",
            stage=ConversationStage.CLOSING,
            candidate_info=session["candidate_info"],
            session_id=session_id
        )
    
    # Process message
    try:
        response, next_stage, updated_info = await candidate_service.process_message(
            user_message=message_request.message,
            candidate_info=session["candidate_info"],
            stage=session["stage"],
            messages=session["messages"]
        )
        
        # Update session
        session["stage"] = next_stage
        session["candidate_info"] = updated_info
        
        return MessageResponse(
            response=response,
            stage=next_stage,
            candidate_info=updated_info,
            session_id=session_id
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Error processing message: {str(e)}"
        )


@app.get("/api/sessions/{session_id}", response_model=SessionData)
async def get_session(session_id: str):
    """
    Get session state.
    
    Args:
        session_id: Unique session identifier
        
    Returns:
        SessionData with full session information
    """
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = sessions[session_id]
    
    return SessionData(
        session_id=session["session_id"],
        created_at=session["created_at"],
        stage=session["stage"],
        candidate_info=CandidateInfo(**session["candidate_info"]),
        messages=session["messages"]
    )


@app.post("/api/sessions/{session_id}/close", response_model=SessionCloseResponse)
async def close_session(session_id: str):
    """
    End session and save data.
    
    Args:
        session_id: Unique session identifier
        
    Returns:
        SessionCloseResponse with status and message
    """
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = sessions[session_id]
    
    # Save session (anonymized)
    try:
        await storage_service.save_session(
            session_id=session_id,
            candidate_info=session["candidate_info"],
            messages=session["messages"]
        )
        
        # Mark session as closed
        session["stage"] = ConversationStage.CLOSING
        
        return SessionCloseResponse(
            status="success",
            session_id=session_id,
            message="Session closed and data saved successfully"
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error closing session: {str(e)}"
        )


@app.get("/api/sessions/{session_id}/progress")
async def get_progress(session_id: str):
    """
    Get session progress (collected vs missing fields).
    
    Args:
        session_id: Unique session identifier
        
    Returns:
        Progress information
    """
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = sessions[session_id]
    
    collected = candidate_service.get_collected_fields(session["candidate_info"])
    missing = candidate_service.get_missing_fields(session["candidate_info"])
    
    return {
        "session_id": session_id,
        "stage": session["stage"],
        "collected_fields": collected,
        "missing_fields": missing,
        "progress_percentage": int((len(collected) / 7) * 100) if collected else 0
    }


@app.get("/api/candidates")
async def get_all_candidates():
    """
    Get all candidate details with their technical assessment results.
    
    Returns:
        List of all candidates with detailed information
    """
    saved_sessions = await storage_service.list_sessions()
    
    candidates = []
    for session in saved_sessions:
        candidate = session.get("candidate", {})
        tech_assessment = session.get("technical_assessment", {})
        
        if candidate.get("email"):
            candidates.append({
                "session_id": session.get("session_id"),
                "timestamp": session.get("timestamp"),
                "name": candidate.get("name"),
                "email": candidate.get("email"),
                "phone": candidate.get("phone"),
                "position": candidate.get("position"),
                "experience_years": candidate.get("experience_years"),
                "location": candidate.get("location"),
                "tech_stack": candidate.get("tech_stack"),
                "questions_asked": tech_assessment.get("total_questions_asked", 0),
                "correct_answers": tech_assessment.get("correct_answers", 0),
                "incorrect_answers": tech_assessment.get("incorrect_answers", 0),
                "qa_details": tech_assessment.get("questions_and_answers", [])
            })
    
    # Sort by timestamp (most recent first)
    candidates.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    
    return {
        "total_candidates": len(candidates),
        "candidates": candidates
    }


@app.get("/api/analytics")
async def get_analytics():
    """
    Get analytics from all saved sessions.
    
    Returns:
        Analytics data including technical assessment results
    """
    saved_sessions = await storage_service.list_sessions()
    
    # Calculate statistics
    total_sessions = len(saved_sessions)
    
    if total_sessions == 0:
        return {
            "total_sessions": 0,
            "message": "No sessions found"
        }
    
    # Tech stack frequency
    tech_frequency = {}
    positions = []
    experience_distribution = {"0-2": 0, "3-5": 0, "6+": 0}
    
    # Technical assessment stats
    total_questions = 0
    total_correct = 0
    total_incorrect = 0
    candidates_list = []
    
    for session in saved_sessions:
        candidate = session.get("candidate", {})
        tech_assessment = session.get("technical_assessment", {})
        
        # Tech stack
        tech_stack = candidate.get("tech_stack", [])
        if tech_stack:
            for tech in tech_stack:
                tech_frequency[tech] = tech_frequency.get(tech, 0) + 1
        
        # Positions
        position = candidate.get("position")
        if position:
            positions.append(position)
        
        # Experience
        exp = candidate.get("experience_years", 0)
        if exp <= 2:
            experience_distribution["0-2"] += 1
        elif exp <= 5:
            experience_distribution["3-5"] += 1
        else:
            experience_distribution["6+"] += 1
        
        # Technical assessment
        total_questions += tech_assessment.get("total_questions_asked", 0)
        total_correct += tech_assessment.get("correct_answers", 0)
        total_incorrect += tech_assessment.get("incorrect_answers", 0)
        
        # Candidate summary
        if candidate.get("email"):
            candidates_list.append({
                "name": candidate.get("name"),
                "email": candidate.get("email"),
                "position": candidate.get("position"),
                "experience_years": candidate.get("experience_years"),
                "questions_asked": tech_assessment.get("total_questions_asked", 0),
                "correct_answers": tech_assessment.get("correct_answers", 0),
                "timestamp": session.get("timestamp")
            })
    
    return {
        "total_sessions": total_sessions,
        "tech_stack_frequency": tech_frequency,
        "top_technologies": sorted(tech_frequency.items(), key=lambda x: x[1], reverse=True)[:10],
        "experience_distribution": experience_distribution,
        "recent_positions": positions[-10:],
        "technical_assessment_summary": {
            "total_questions_asked": total_questions,
            "total_correct_answers": total_correct,
            "total_incorrect_answers": total_incorrect,
            "average_correct_rate": f"{(total_correct / total_questions * 100):.1f}%" if total_questions > 0 else "N/A"
        },
        "recent_candidates": candidates_list[-10:]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
