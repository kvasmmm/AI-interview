from datetime import datetime
from fastapi import APIRouter, Body, HTTPException, status
from sqlalchemy.orm import Session
from fastapi import Depends
from db import get_db
from models import DemoRequest, User
from pydantic import BaseModel

router = APIRouter(prefix="/demo", tags=["demo"])

class DemoRequestCreate(BaseModel):
    name: str
    email: str
@router.post("/request", status_code=status.HTTP_201_CREATED)
async def create_demo_request(
    demo_data: DemoRequestCreate = Body(...),
    db: Session = Depends(get_db)
):
    """Create a new demo request."""
    try:
        new_request = DemoRequest(
            name=demo_data.name,
            email=demo_data.email,
            created_at=datetime.now()
        )
        
        db.add(new_request)
        db.commit()
        db.refresh(new_request)
        
        return {"success": True, "message": "Demo request submitted successfully"}
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to submit demo request: {str(e)}"
        )