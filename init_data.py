"""Script to initialize database with basic data."""
import os
import logging
from datetime import datetime, timedelta

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database import DATABASE_URL
from models import Base, User, Subscription, UserProfile
from auth import get_password_hash

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger("init-data")

def create_admin_user(db_session):
    """Create an admin user if it doesn't exist."""
    admin_email = os.getenv("ADMIN_EMAIL", "admin@example.com")
    admin_password = os.getenv("ADMIN_PASSWORD")
    if not admin_password:
        raise RuntimeError("ADMIN_PASSWORD environment variable is not set")
    
    # Check if admin already exists
    admin = db_session.query(User).filter(User.email == admin_email).first()
    
    if admin:
        logger.info(f"Admin user {admin_email} already exists")
        return admin
    
    # Create admin user
    logger.info(f"Creating admin user: {admin_email}")
    
    admin = User(
        email=admin_email,
        hashed_password=get_password_hash(admin_password),
        full_name="Admin User",
        is_admin=True,
        is_active=True,
        created_at=datetime.now()
    )
    
    db_session.add(admin)
    db_session.commit()
    logger.info(f"Admin user created: {admin.id}")
    
    return admin

def create_demo_user(db_session):
    """Create a demo user if it doesn't exist."""
    demo_email = os.getenv("DEMO_EMAIL", "demo@example.com")
    demo_password = os.getenv("DEMO_PASSWORD")
    if not demo_password:
        raise RuntimeError("DEMO_PASSWORD environment variable is not set")
    
    # Check if demo user already exists
    demo = db_session.query(User).filter(User.email == demo_email).first()
    
    if demo:
        logger.info(f"Demo user {demo_email} already exists")
        return demo
    
    # Create demo user
    logger.info(f"Creating demo user: {demo_email}")
    
    demo = User(
        email=demo_email,
        hashed_password=get_password_hash(demo_password),
        full_name="Demo User",
        is_admin=False,
        is_active=True,
        created_at=datetime.now()
    )
    
    db_session.add(demo)
    db_session.commit()
    logger.info(f"Demo user created: {demo.id}")
    
    return demo

def create_subscription(db_session, user, plan="free", monthly_quota=25):
    """Create a subscription for the user."""
    # Check if subscription already exists
    sub = db_session.query(Subscription).filter(
        Subscription.user_id == user.id,
        Subscription.status == "active"
    ).first()
    
    if sub:
        logger.info(f"Subscription for user {user.id} already exists")
        return sub
    
    # Create subscription
    logger.info(f"Creating {plan} subscription for user: {user.id}")
    
    subscription = Subscription(
        user_id=user.id,
        plan=plan,
        status="active",
        monthly_quota=monthly_quota,
        created_at=datetime.now(),
        expires_at=datetime.now() + timedelta(days=365)  # 1 year
    )
    
    db_session.add(subscription)
    db_session.commit()
    logger.info(f"Subscription created: {subscription.id}")
    
    return subscription

def create_profile(db_session, user):
    """Create a profile for the user."""
    # Check if profile already exists
    profile = db_session.query(UserProfile).filter(
        UserProfile.user_id == user.id
    ).first()
    
    if profile:
        logger.info(f"Profile for user {user.id} already exists")
        return profile
    
    # Create profile
    logger.info(f"Creating profile for user: {user.id}")
    
    system_prompt = """You are an AI interview assistant. Your goal is to help the user practice interview skills.
When responding, try to use natural language with occasional filler words or pauses to sound more human-like.
Provide thoughtful, constructive feedback on the user's answers, and offer suggestions for improvement.
Be encouraging and supportive, but also honest in your assessment."""
    
    profile = UserProfile(
        user_id=user.id,
        system_prompt=system_prompt,
        created_at=datetime.now(),
        updated_at=datetime.now()
    )
    
    db_session.add(profile)
    db_session.commit()
    logger.info(f"Profile created: {profile.id}")
    
    return profile

def init_data():
    """Initialize the database with basic data."""
    logger.info("Initializing database...")
    
    # Create engine and session
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        # Create admin user
        admin = create_admin_user(db)
        
        # Create admin profile
        create_profile(db, admin)
        
        # Create admin subscription (premium)
        create_subscription(db, admin, "premium", 999999)
        
        # Create demo user
        demo = create_demo_user(db)
        
        # Create demo profile
        create_profile(db, demo)
        
        # Create demo subscription (basic)
        create_subscription(db, demo, "basic", 100)
        
        logger.info("Database initialization completed successfully")
        
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        db.rollback()
        raise
    
    finally:
        db.close()

if __name__ == "__main__":
    # Create tables
    engine = create_engine(DATABASE_URL)
    Base.metadata.create_all(bind=engine)
    
    # Initialize data
    init_data()