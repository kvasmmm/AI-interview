# routes/demo_requests.py
from datetime import datetime
from fastapi import APIRouter, Body, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from fastapi import Depends
from db import get_db
from models import DemoRequest
from pydantic import BaseModel, EmailStr
from utils.email_sender import send_demo_confirmation_email, send_admin_notification_email
from utils.telegram_notifier import send_telegram_notification

router = APIRouter(prefix="/demo", tags=["demo"])

class DemoRequestCreate(BaseModel):
    name: str
    email: EmailStr

def process_demo_request(name: str, email: str):
    """
    Background task to process demo request - sends notifications via email and Telegram.
    """
    # Send confirmation email to the user
    send_demo_confirmation_email(email, name)
    
    # Send notification email to admin
    send_admin_notification_email(name, email)
    
    # Send Telegram notification
    telegram_message = f"""
🔔 <b>New Demo Request</b> 🚀

<b>Name:</b> {name}
<b>Email:</b> {email}
"""
    send_telegram_notification(telegram_message)

@router.post("/request", status_code=status.HTTP_201_CREATED)
async def create_demo_request(
    demo_data: DemoRequestCreate = Body(...),
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db)
):
    """Create a new demo request and send notifications."""
    try:
        new_request = DemoRequest(
            name=demo_data.name,
            email=demo_data.email,
            created_at=datetime.now()
        )
        
        db.add(new_request)
        db.commit()
        db.refresh(new_request)
        
        # Add notification tasks as background tasks
        if background_tasks:
            background_tasks.add_task(
                process_demo_request,
                name=demo_data.name,
                email=demo_data.email
            )
        else:
            # If background tasks not available, send notifications directly
            process_demo_request(demo_data.name, demo_data.email)
        
        return {"success": True, "message": "Demo request submitted successfully"}
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to submit demo request: {str(e)}"
        )