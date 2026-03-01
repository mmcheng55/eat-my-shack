"""
Authentication Endpoints
API routes for user authentication with bearer tokens
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import timedelta
from app.api.deps import get_db, get_current_user
from app.schemas.user import UserLogin, Token, User
from app.services.user_service import UserService
from app.core.security import create_access_token
from app.core.config import settings


router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/login", response_model=Token)
async def login(
    user_login: UserLogin,
    db: AsyncSession = Depends(get_db)
):
    """
    Login with username and password to get access token.

    Args:
        user_login: User credentials (username and password)
        db: Database session

    Returns:
        Token response with access token and user data

    Raises:
        HTTPException: If credentials are invalid
    """
    user = await UserService.authenticate_by_username(
        db, user_login.username, user_login.password
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Create access token
    access_token_expires = timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    access_token = create_access_token(
        subject=user.id, expires_delta=access_token_expires
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user
    }


@router.get("/me", response_model=User)
async def get_current_user_profile(
    current_user: User = Depends(get_current_user)
):
    """
    Get current authenticated user profile.

    Args:
        current_user: Current authenticated user from bearer token

    Returns:
        Current user data
    """
    return current_user


@router.post("/logout")
async def logout(current_user: User = Depends(get_current_user)):
    """
    Logout the current user.
    Note: This is a simple endpoint that just validates the token.
    For a complete implementation, consider implementing token blacklisting.

    Args:
        current_user: Current authenticated user

    Returns:
        Logout success message
    """
    return {
        "message": "Successfully logged out",
        "user_id": current_user.id
    }

