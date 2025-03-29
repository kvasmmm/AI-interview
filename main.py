"""Main FastAPI application for AI Interview Assistant."""
import os
import logging
from contextlib import asynccontextmanager
from typing import Optional
from fastapi.responses import JSONResponse

from fastapi import FastAPI, Request, HTTPException, status, Response, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import whisper
from sqlalchemy.orm import Session

from database import get_db, init_db
# Add this import with the other route imports
from routes import users, profiles, interviews, demo_requests


from models import User

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger("ai-interview-assistant")

# Initialize Whisper model
whisper_model = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize Whisper model on startup
    global whisper_model
    logger.info("Loading Whisper model...")
    whisper_model = whisper.load_model("base")
    logger.info("Whisper model loaded successfully")
    
    # Initialize database
    init_db()
    
    # Create admin user if not exists
    from auth import get_password_hash
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from database import DATABASE_URL
    
    # Create engine and session
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        # Check for admin user
        admin = db.query(User).filter(User.is_admin == True).first()
        
        if not admin:
            # Create admin user
            admin_email = os.getenv("ADMIN_EMAIL", "admin@example.com")
            admin_password = os.getenv("ADMIN_PASSWORD", "adminpassword")
            
            logger.info(f"Creating admin user with email: {admin_email}")
            
            admin_user = User(
                email=admin_email,
                hashed_password=get_password_hash(admin_password),
                full_name="Admin User",
                is_admin=True
            )
            
            db.add(admin_user)
            db.commit()
            
            logger.info("Admin user created successfully")
        
    except Exception as e:
        logger.error(f"Error creating admin user: {e}")
    
    finally:
        db.close()
    
    yield
    
    # Clean up resources
    logger.info("Shutting down...")

# Create FastAPI app
app = FastAPI(
    title="AI Interview Assistant API",
    description="API for AI Interview Assistant SaaS",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5500", "http://127.0.0.1:5500", "https://arianawaltz.live"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# Log CORS middleware execution for debugging
@app.middleware("http")
async def log_cors(request: Request, call_next):
    logger.info(f"Processing CORS for request: {request.method} {request.url.path}")
    response = await call_next(request)
    logger.info(f"CORS headers added: {response.headers.get('Access-Control-Allow-Origin')}")
    return response

# API request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    path = request.url.path
    method = request.method
    response = await call_next(request)
    logger.info(f"{method} {path} - {response.status_code}")
    return response

# API rate limiting middleware (simple implementation)
@app.middleware("http")
async def rate_limit(request: Request, call_next):
    # Get client IP
    client_ip = request.client.host
    
    # Simple in-memory rate limiting (in production, use Redis or similar)
    import time
    
    # Store request timestamps per IP
    if not hasattr(app, "rate_limit_store"):
        app.rate_limit_store = {}
    
    # Clean up old entries
    current_time = time.time()
    if not hasattr(app, "last_cleanup"):
        app.last_cleanup = current_time
    
    if current_time - app.last_cleanup > 60:  # Cleanup every minute
        for ip in list(app.rate_limit_store.keys()):
            app.rate_limit_store[ip] = [ts for ts in app.rate_limit_store[ip] if current_time - ts < 60]
            if not app.rate_limit_store[ip]:
                del app.rate_limit_store[ip]
        app.last_cleanup = current_time
    
    # Check rate limit
    if client_ip not in app.rate_limit_store:
        app.rate_limit_store[client_ip] = []
    
    # Add current request timestamp
    app.rate_limit_store[client_ip].append(current_time)
    
    # Count requests in the last minute
    recent_requests = len([ts for ts in app.rate_limit_store[client_ip] if current_time - ts < 60])
    
    # Rate limit: 60 requests per minute
    if recent_requests > 60:
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={"detail": "Too many requests. Please try again later."}
        )
    
    # Proceed with request
    return await call_next(request)

# Include routers
app.include_router(users.router)
app.include_router(profiles.router)
app.include_router(interviews.router)
app.include_router(demo_requests.router)
# Root endpoint
@app.get("/")
async def root():
    return {
        "name": "AI Interview Assistant API",
        "version": "1.0.0",
        "status": "active"
    }

# Health check endpoint
@app.get("/health")
async def health():
    return {"status": "ok"}

# Admin health check
@app.get("/admin/health", dependencies=[Depends(users.get_admin_user)])
async def admin_health(db: Session = Depends(get_db)):
    """Health check endpoint that requires admin authentication."""
    # Count users
    user_count = db.query(User).count()
    
    return {
        "status": "ok",
        "database": "connected",
        "user_count": user_count,
        "whisper_model": whisper_model.name if whisper_model else None
    }

# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    logger.error(f"HTTP error: {exc.status_code} - {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled error: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"}
    )
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)