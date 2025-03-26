"""Interview session management endpoints."""
print("Registering session reorder endpoint")
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
import logging
from fastapi import APIRouter, Depends, HTTPException, status, File, UploadFile, Body
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy.sql import func
import uuid
import whisper
import tempfile
import os
from openai import OpenAI
from typing import List

from auth import get_current_active_user, get_api_key_user, get_current_user_any_auth
from db import get_db  # Updated import to use db.py
from models import User, InterviewSession, Message, UsageLog, UserProfile, Subscription

router = APIRouter(prefix="/interviews", tags=["interviews"])
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

# Initialize models
whisper_model = None
openai_client = None

def get_whisper_model():
    global whisper_model
    if whisper_model is None:
        whisper_model = whisper.load_model("base")
    return whisper_model

def get_openai_client():
    global openai_client
    if openai_client is None:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="OpenAI API key not configured",
            )
        openai_client = OpenAI(api_key=api_key)
    return openai_client

# Models
class SessionCreate(BaseModel):
    title: Optional[str] = "New Interview Session"
    assistant_prompt: Optional[str] = None

class SessionResponse(BaseModel):
    id: str
    title: str
    created_at: datetime
    updated_at: Optional[datetime]
    message_count: int
    assistant_prompt: Optional[str]
    position: int  # Ensure position is included

    class Config:
        from_attributes = True

class MessageCreate(BaseModel):
    content: str
    role: str = "user"

class MessageResponse(BaseModel):
    id: str
    role: str
    content: str
    created_at: str  # ISO format string

class GenerationRequest(BaseModel):
    text: str
    session_id: Optional[str] = None
    conversation_history: Optional[List[dict]] = None
    assistant_prompt: Optional[str] = None

class GenerationResponse(BaseModel):
    response: str
    tokens_used: int

class TranscriptionResponse(BaseModel):
    text: str

# Endpoints
@router.post("/sessions", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
async def create_session(
    session_data: SessionCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Create a new interview session."""
    max_position = db.query(func.max(InterviewSession.position)).filter(
        InterviewSession.user_id == current_user.id
    ).scalar() or 0

    # Get current timestamp for both created_at and updated_at
    now = datetime.now(timezone.utc)

    new_session = InterviewSession(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        title=session_data.title,
        assistant_prompt=session_data.assistant_prompt,
        position=max_position + 1,  # Set position as the next available
        created_at=now,             # Add this line
        updated_at=now              # Ensure updated_at is also set
    )
    db.add(new_session)
    db.commit()
    db.refresh(new_session)

    return {
        "id": new_session.id,
        "title": new_session.title,
        "created_at": new_session.created_at,
        "updated_at": new_session.updated_at,
        "message_count": 0,
        "assistant_prompt": new_session.assistant_prompt,
        "position": new_session.position,
    }

@router.put("/sessions/reorder", response_model=dict)
async def reorder_sessions(
    session_positions: List[Dict[str, Any]] = Body(...),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update the positions of interview sessions."""
    try:
        for position_data in session_positions:
            session_id = position_data.get("id")
            new_position = position_data.get("position")
            
            if not session_id or new_position is None:
                continue
                
            session = db.query(InterviewSession).filter(
                InterviewSession.id == session_id,
                InterviewSession.user_id == current_user.id
            ).first()
            
            if session:
                session.position = new_position
                
        db.commit()
        return {"message": "Session positions updated successfully"}
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update session positions: {str(e)}"
        )
    
@router.get("/sessions", response_model=List[SessionResponse])
async def list_sessions(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """List all interview sessions for the current user, sorted by position."""
    sessions = db.query(InterviewSession).filter(
        InterviewSession.user_id == current_user.id
    ).order_by(InterviewSession.position.asc()).all()  # Sort by position
    
    result = []
    for session in sessions:
        message_count = db.query(Message).filter(
            Message.session_id == session.id
        ).count()
        
        result.append({
            "id": session.id,
            "title": session.title,
            "created_at": session.created_at,
            "updated_at": session.updated_at,
            "message_count": message_count,
            "assistant_prompt": session.assistant_prompt,
            "position": session.position,  # Include position
        })
    
    return result

@router.get("/sessions/{session_id}", response_model=SessionResponse)
async def get_session(
    session_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get details for a specific interview session."""
    session = db.query(InterviewSession).filter(
        InterviewSession.id == session_id,
        InterviewSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )
    
    message_count = db.query(Message).filter(
        Message.session_id == session_id
    ).count()
    
    return {
        "id": session.id,
        "title": session.title,
        "created_at": session.created_at,
        "updated_at": session.updated_at,
        "message_count": message_count,
        "assistant_prompt": session.assistant_prompt,
        "position": session.position,  # Include position
    }

@router.put("/sessions/{session_id}", response_model=SessionResponse)
async def update_session(
    session_id: str,
    session_data: SessionCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update an interview session."""
    session = db.query(InterviewSession).filter(
        InterviewSession.id == session_id,
        InterviewSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )
    
    session.title = session_data.title
    session.assistant_prompt = session_data.assistant_prompt
    session.updated_at = datetime.now(timezone.utc)
    
    db.commit()
    db.refresh(session)
    
    return {
        "id": session.id,
        "title": session.title,
        "created_at": session.created_at,
        "updated_at": session.updated_at,
        "message_count": db.query(Message).filter(Message.session_id == session.id).count(),
        "assistant_prompt": session.assistant_prompt,
        "position": session.position,  # Include position
    }

@router.delete("/sessions/{session_id}")
async def delete_session(
    session_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Delete an interview session."""
    session = db.query(InterviewSession).filter(
        InterviewSession.id == session_id,
        InterviewSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )
    
    # Delete all messages associated with the session (handled by cascade in model)
    db.delete(session)
    db.commit()
    
    return {"message": "Session deleted successfully"}


    
@router.post("/sessions/{session_id}/messages", response_model=MessageResponse)
async def add_message(
    session_id: str,
    message_data: MessageCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Add a message to an interview session."""
    logger.info(f"Adding message to session {session_id} for user {current_user.id}")
    logger.info(f"Message data: {message_data.dict()}")

    session = db.query(InterviewSession).filter(
        InterviewSession.id == session_id,
        InterviewSession.user_id == current_user.id
    ).first()
    
    if not session:
        logger.error(f"Session {session_id} not found for user {current_user.id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )
    
    # Get current timestamp
    now = datetime.now(timezone.utc)
    
    new_message = Message(
        id=str(uuid.uuid4()),
        session_id=session_id,
        role=message_data.role,
        content=message_data.content,
        created_at=now  # Add created_at timestamp
    )
    
    try:
        db.add(new_message)
        session.updated_at = now  # Use same timestamp for session update
        db.commit()
        db.refresh(new_message)
        logger.info(f"Message added successfully: {new_message.id}")
    except Exception as e:
        logger.error(f"Failed to add message: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add message: {str(e)}"
        )
    
    return {
        "id": new_message.id,
        "role": new_message.role,
        "content": new_message.content,
        "created_at": new_message.created_at.isoformat() if new_message.created_at else None,
    }
@router.get("/sessions/{session_id}/messages", response_model=List[MessageResponse])
async def list_messages(
    session_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """List all messages in an interview session."""
    session = db.query(InterviewSession).filter(
        InterviewSession.id == session_id,
        InterviewSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )
    
    messages = db.query(Message).filter(
        Message.session_id == session_id
    ).order_by(Message.created_at).all()
    
    return [
        {
            "id": msg.id,
            "role": msg.role,
            "content": msg.content,
            "created_at": msg.created_at.isoformat() if msg.created_at else None,
        }
        for msg in messages
    ]

@router.post("/transcribe", response_model=TranscriptionResponse)
async def transcribe_audio(
    file: UploadFile = File(...),
    user_data: dict = Depends(get_current_user_any_auth),
    db: Session = Depends(get_db)
):
    """Transcribe audio file to text using Whisper."""
    user = None
    if isinstance(user_data, User):
        user = user_data
    else:
        user = db.query(User).filter(User.id == user_data["user_id"]).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication",
        )
    
    # Get current timestamp
    now = datetime.now(timezone.utc)
    
    subscription = db.query(Subscription).filter(
        Subscription.user_id == user.id,
        Subscription.status == "active"
    ).first()
    
    if not subscription:
        subscription = Subscription(
            user_id=user.id,
            plan="free",
            status="active",
            monthly_quota=10,
            created_at=now
        )
        db.add(subscription)
        db.commit()
    
    start_of_month = datetime(now.year, now.month, 1, tzinfo=timezone.utc)
    
    usage_count = db.query(UsageLog).filter(
        UsageLog.user_id == user.id,
        UsageLog.created_at >= start_of_month
    ).count()
    
    if usage_count >= subscription.monthly_quota:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Monthly usage quota exceeded. Please upgrade your subscription."
        )
    
    temp_file_path = f"temp_{file.filename}"
    try:
        with open(temp_file_path, "wb") as buffer:
            buffer.write(await file.read())
        
        model = get_whisper_model()
        result = model.transcribe(temp_file_path)
        transcription = result["text"]
        
        usage_log = UsageLog(
            user_id=user.id,
            endpoint="transcribe",
            request_path="/interviews/transcribe",
            request_method="POST",
            created_at=now
        )
        db.add(usage_log)
        db.commit()
        
        return {"text": transcription}
    
    finally:
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
@router.post("/generate", response_model=GenerationResponse)
async def generate_response(
    request: GenerationRequest,
    user_data: dict = Depends(get_current_user_any_auth),
    db: Session = Depends(get_db)
):
    """Generate a response using OpenAI."""
    user = None
    if isinstance(user_data, User):
        user = user_data
    else:
        user = db.query(User).filter(User.id == user_data["user_id"]).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication",
        )
    
    # Get current timestamp
    now = datetime.now(timezone.utc)
    
    subscription = db.query(Subscription).filter(
        Subscription.user_id == user.id,
        Subscription.status == "active"
    ).first()
    
    if not subscription:
        subscription = Subscription(
            user_id=user.id,
            plan="free",
            status="active",
            monthly_quota=10,
            created_at=now
        )
        db.add(subscription)
        db.commit()
    
    start_of_month = datetime(now.year, now.month, 1, tzinfo=timezone.utc)
    
    usage_count = db.query(UsageLog).filter(
        UsageLog.user_id == user.id,
        UsageLog.created_at >= start_of_month
    ).count()
    
    if usage_count >= subscription.monthly_quota:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Monthly usage quota exceeded. Please upgrade your subscription."
        )
    
    system_prompt = None
    if request.session_id:
        session = db.query(InterviewSession).filter(
            InterviewSession.id == request.session_id,
            InterviewSession.user_id == user.id
        ).first()
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found",
            )
        system_prompt = request.assistant_prompt or session.assistant_prompt
    
    if not system_prompt:
        profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
        if not profile:
            profile = UserProfile(
                user_id=user.id,
                system_prompt="You are an AI interview assistant. Answer questions naturally, including occasional filler words and pauses to sound more human-like.",
                created_at=now,
                updated_at=now
            )
            db.add(profile)
            db.commit()
        system_prompt = profile.system_prompt
    
    messages = [
        {"role": "system", "content": system_prompt}
    ]
    
    if request.session_id and not request.conversation_history:
        session_messages = db.query(Message).filter(
            Message.session_id == request.session_id
        ).order_by(Message.created_at).all()
        for msg in session_messages:
            messages.append({"role": msg.role, "content": msg.content})
    elif request.conversation_history:
        messages.extend(request.conversation_history)
    
    messages.append({"role": "user", "content": request.text})
    
    try:
        client = get_openai_client()
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            temperature=0.7,
            max_tokens=300,
        )
        
        # Safely get the reply from the response
        reply = response.choices[0].message.content
        tokens_used = response.usage.total_tokens
        
        usage_log = UsageLog(
            user_id=user.id,
            endpoint="generate",
            tokens_used=tokens_used,
            request_path="/interviews/generate",
            request_method="POST",
            created_at=now
        )
        db.add(usage_log)
        
        if request.session_id:
            session = db.query(InterviewSession).filter(
                InterviewSession.id == request.session_id,
                InterviewSession.user_id == user.id
            ).first()
            
            if session:
                user_message = Message(
                    id=str(uuid.uuid4()),
                    session_id=request.session_id,
                    role="user",
                    content=request.text,
                    created_at=now
                )
                db.add(user_message)
                
                assistant_message = Message(
                    id=str(uuid.uuid4()),
                    session_id=request.session_id,
                    role="assistant",
                    content=reply,
                    created_at=now
                )
                db.add(assistant_message)
                
                session.updated_at = now
        
        db.commit()
        
        return {"response": reply, "tokens_used": tokens_used}
    
    except Exception as e:
        db.rollback()  # Roll back any partial changes
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate response: {str(e)}",
        )