"""Authentication and authorization system for the AI Interview Assistant API."""
from datetime import datetime, timedelta
from typing import Optional, Union, Dict, Any

from fastapi import Depends, HTTPException, status, Security
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm, APIKeyHeader
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy.orm import Session

from db import get_db  # Updated to use db.py
from models import User, APIKey

# Security configuration
import os
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY environment variable is not set")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Security schemes
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/users/token")  # Updated to match the endpoint
api_key_header = APIKeyHeader(name="api-key", auto_error=False)

# Models
class Token(BaseModel):
    access_token: str
    token_type: str
    user_id: str
    is_admin: bool

class TokenData(BaseModel):
    username: Optional[str] = None
    is_admin: bool = False

class UserCreate(BaseModel):
    email: str
    password: str
    full_name: Optional[str] = None

class UserResponse(BaseModel):
    id: str
    email: str
    full_name: Optional[str] = None
    is_active: bool  # Added to match frontend Profile interface
    is_admin: bool
    created_at: datetime

    class Config:
        from_attributes = True  # Enable ORM mode for SQLAlchemy models

# Helper functions
def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against a hash."""
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    """Generate password hash."""
    return pwd_context.hash(password)

def authenticate_user(db: Session, username: str, password: str) -> Union[User, bool]:
    """Authenticate a user with username and password."""
    user = db.query(User).filter(User.email == username).first()
    if not user or not verify_password(password, user.hashed_password):
        return False
    return user

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a new JWT token."""
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    
    return encoded_jwt

async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    """Get the current user from JWT token."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        is_admin: bool = payload.get("is_admin", False)
        
        if username is None:
            raise credentials_exception
            
        token_data = TokenData(username=username, is_admin=is_admin)
    except JWTError:
        raise credentials_exception
        
    user = db.query(User).filter(User.email == token_data.username).first()
    
    if user is None:
        raise credentials_exception
        
    return user

async def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    """Get the current active user."""
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

async def get_admin_user(current_user: User = Depends(get_current_user)) -> User:
    """Get the current user and verify they are an admin."""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to perform this action",
        )
    return current_user

# API Key authentication
def verify_api_key(api_key: str, db: Session) -> Optional[Dict[str, Any]]:
    """Verify if the API key is valid and active."""
    if not api_key:
        return None
    
    key = db.query(APIKey).filter(APIKey.key == api_key).first()
    
    if not key:
        return None
    
    if not key.is_active:
        return None
    
    if key.expires_at and key.expires_at < datetime.utcnow():
        return None
    
    # Get associated user
    user = db.query(User).filter(User.id == key.user_id).first()
    if not user or not user.is_active:
        return None
    
    return {
        "key_id": key.id,
        "user_id": key.user_id,
        "is_admin": user.is_admin
    }

async def get_api_key_user(
    api_key: str = Security(api_key_header),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """Authenticate with API key."""
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key required",
            headers={"WWW-Authenticate": "APIKey"},
        )
        
    key_data = verify_api_key(api_key, db)
    
    if not key_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired API key",
            headers={"WWW-Authenticate": "APIKey"},
        )
    
    return key_data

# Combined auth for routes that can use either JWT or API key
async def get_current_user_any_auth(
    token: Optional[str] = Depends(oauth2_scheme),
    api_key: Optional[str] = Security(api_key_header),
    db: Session = Depends(get_db)
) -> User:
    """Authenticate with either JWT token or API key."""
    if token:
        # Try JWT auth
        try:
            return await get_current_user(token, db)
        except HTTPException:
            pass
    
    if api_key:
        # Try API key auth
        key_data = verify_api_key(api_key, db)
        if key_data:
            user = db.query(User).filter(User.id == key_data["user_id"]).first()
            if user:
                return user
    
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication credentials",
        headers={"WWW-Authenticate": "Bearer or APIKey"},
    )

# Admin key authentication for routes that need administrator access
async def get_admin_any_auth(user: User = Depends(get_current_user_any_auth)) -> User:
    """Check if the authenticated user is an administrator."""
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    return user

# Create API key function
def create_api_key(db: Session, user_id: str, days_valid: Optional[int] = 30) -> str:
    """Create a new API key for a user."""
    import uuid
    
    key_id = str(uuid.uuid4())
    api_key = f"iaias_{uuid.uuid4().hex}"
    
    now = datetime.now()
    expires_at = now + timedelta(days=days_valid) if days_valid else None
    
    db_key = APIKey(
        id=key_id,
        user_id=user_id,
        key=api_key,
        is_active=True,
        created_at=now,
        expires_at=expires_at
    )
    
    db.add(db_key)
    db.commit()
    db.refresh(db_key)
    
    return api_key