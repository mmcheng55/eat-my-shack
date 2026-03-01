"""
User Endpoints (Controllers)
API routes for user operations
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_db, get_current_user
from app.schemas.user import User, UserCreate, UserUpdate
from app.services.user_service import UserService


router = APIRouter()


@router.post("/", response_model=User, status_code=status.HTTP_201_CREATED)
async def create_user(user_create: UserCreate, db: AsyncSession = Depends(get_db)):
    """
    Create a new user (public endpoint for registration).

    Args:
        user_create: User creation data
        db: Database session

    Returns:
        Created user
    """
    user = await UserService.create(db, user_create)
    return user


