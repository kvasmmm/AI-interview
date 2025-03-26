"""User authentication and management endpoints."""
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi.responses import JSONResponse
from fastapi import APIRouter, Depends, HTTPException, status, Form
from sqlalchemy.orm import Session

from auth import (
    UserCreate, UserResponse, Token, 
    get_password_hash, authenticate_user, create_access_token,
    get_current_active_user, get_admin_user, create_api_key,
    ACCESS_TOKEN_EXPIRE_MINUTES
)
from db import get_db  # Updated to use db.py
from models import User, APIKey, Subscription, UserProfile

router = APIRouter(prefix="/users", tags=["users"])

@router.post("/register", response_model=None)
async def register_user(user_data: UserCreate, db: Session = Depends(get_db)):
    """Register a new user."""
    try:
        # Check if email is already registered
        existing_user = db.query(User).filter(User.email == user_data.email).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered",
            )
        
        # Use current time for all timestamps
        now = datetime.utcnow()
        
        # Create new user
        hashed_password = get_password_hash(user_data.password)
        new_user = User(
            email=user_data.email,
            hashed_password=hashed_password,
            full_name=user_data.full_name,
            is_admin=False,
            is_active=True,
            created_at=now
        )
        
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        # Create default user profile
        profile = UserProfile(
            user_id=new_user.id,
            system_prompt="You are an AI interview assistant. Answer questions naturally, including occasional filler words and pauses to sound more human-like.",
            created_at=now,
            updated_at=now
        )
        db.add(profile)
        
        # Create free subscription with 1 year expiry
        subscription = Subscription(
            user_id=new_user.id,
            plan="free",
            status="active",
            monthly_quota=10,
            created_at=now,
            expires_at=now + timedelta(days=365)
        )
        db.add(subscription)
        
        db.commit()
        
        return JSONResponse(
            status_code=status.HTTP_201_CREATED,
            content={"message": "User registered successfully", "email": new_user.email}
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to register user: {str(e)}",
        )

@router.post("/token", response_model=Token)
async def login_for_access_token(
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    """Get an access token for authenticated API access."""
    user = authenticate_user(db, email, password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email, "is_admin": user.is_admin},
        expires_delta=access_token_expires,
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user_id": user.id,
        "is_admin": user.is_admin
    }

@router.get("/me", response_model=UserResponse)
async def read_users_me(current_user: User = Depends(get_current_active_user)):
    """Get the current authenticated user."""
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        is_active=current_user.is_active,
        is_admin=current_user.is_admin,
        created_at=current_user.created_at
    )

@router.post("/api-keys")
async def create_user_api_key(days_valid: Optional[int] = 30, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Create a new API key for the current user."""
    api_key = create_api_key(db, current_user.id, days_valid)
    
    return {"key": api_key, "expires_in_days": days_valid or "never"}

@router.get("/api-keys", response_model=List[dict])
async def list_user_api_keys(current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """List all API keys for the current user."""
    keys = db.query(APIKey).filter(
        APIKey.user_id == current_user.id,
        APIKey.is_active == True
    ).all()
    
    return [
        {
            "id": key.id,
            "key": key.key[:10] + "..." + key.key[-5:],
            "created_at": key.created_at,
            "expires_at": key.expires_at,
        }
        for key in keys
    ]

@router.delete("/api-keys/{key_id}")
async def revoke_user_api_key(key_id: str, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Revoke an API key."""
    key = db.query(APIKey).filter(
        APIKey.id == key_id,
        APIKey.user_id == current_user.id
    ).first()
    
    if not key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found",
        )
    
    key.is_active = False
    db.commit()
    
    return {"message": "API key revoked successfully"}

@router.get("/subscription")
async def get_user_subscription(current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Get the current user's subscription information."""
    subscription = db.query(Subscription).filter(
        Subscription.user_id == current_user.id,
        Subscription.status == "active"
    ).first()
    
    if not subscription:
        # Return free tier info if no active subscription
        return {
            "plan": "free",
            "status": "active",
            "monthly_quota": 10,
            "usage_this_month": 0,
        }
    
    # Get usage for current month
    now = datetime.utcnow()
    start_of_month = datetime(now.year, now.month, 1, tzinfo=now.tzinfo)
    
    from models import UsageLog
    usage = db.query(UsageLog).filter(
        UsageLog.user_id == current_user.id,
        UsageLog.created_at >= start_of_month
    ).count()
    
    return {
        "plan": subscription.plan,
        "status": subscription.status,
        "monthly_quota": subscription.monthly_quota,
        "usage_this_month": usage,
        "expires_at": subscription.expires_at,
    }

# Admin routes
@router.get("/admin/all", response_model=List[UserResponse])
async def list_all_users(admin_user: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    """List all users (admin only)."""
    users = db.query(User).all()
    return users

@router.post("/admin/create-admin")
async def create_admin_user(user_data: UserCreate, admin_user: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    """Create a new admin user (admin only)."""
    # Check if email is already registered
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    
    # Create new admin user
    hashed_password = get_password_hash(user_data.password)
    new_user = User(
        email=user_data.email,
        hashed_password=hashed_password,
        full_name=user_data.full_name,
        is_admin=True,
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    return {"id": new_user.id, "email": new_user.email, "is_admin": new_user.is_admin}