"""User profile management endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from models import User, UserProfile, Subscription
from auth import get_current_active_user
from database import get_db
from models import User, UserProfile

router = APIRouter(prefix="/profiles", tags=["profiles"])

class ProfileUpdate(BaseModel):
    system_prompt: str

class ProfileResponse(BaseModel):
    email: str
    subscription: str
    system_prompt: str

@router.get("/", response_model=ProfileResponse)
async def get_user_profile(current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Get the current user's profile."""
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if not profile:
        profile = UserProfile(
            user_id=current_user.id,
            system_prompt="You are an AI interview assistant. Answer questions naturally, including occasional filler words and pauses to sound more human-like."
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)
    
    subscription = db.query(Subscription).filter(
        Subscription.user_id == current_user.id,
        Subscription.status == "active"
    ).first()
    
    return {
        "email": current_user.email,
        "subscription": subscription.plan if subscription else "free",
        "system_prompt": profile.system_prompt,
    }

@router.post("/update", response_model=ProfileResponse)
async def update_user_profile(
    profile_data: ProfileUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update the current user's profile."""
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    
    if not profile:
        # Create new profile
        profile = UserProfile(
            user_id=current_user.id,
            system_prompt=profile_data.system_prompt
        )
        db.add(profile)
    else:
        # Update existing profile
        profile.system_prompt = profile_data.system_prompt
    
    db.commit()
    db.refresh(profile)
    
    return profile