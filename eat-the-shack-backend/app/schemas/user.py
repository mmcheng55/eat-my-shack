"""
User Schemas
Pydantic models for User validation and serialization
"""

from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import Optional


class UserBase(BaseModel):
    """Base User schema with common attributes"""

    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    full_name: Optional[str] = None
    is_active: bool = True


class UserCreate(UserBase):
    """Schema for creating a new user"""

    password: str = Field(..., min_length=8, max_length=100)


class UserUpdate(BaseModel):
    """Schema for updating a user"""

    email: Optional[EmailStr] = None
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    full_name: Optional[str] = None
    password: Optional[str] = Field(None, min_length=8, max_length=100)
    is_active: Optional[bool] = None


class UserInDBBase(UserBase):
    """Base schema for user in database"""

    id: int
    is_superuser: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class User(UserInDBBase):
    """Schema for user response"""


class UserLogin(BaseModel):
    """Schema for user login"""

    username: str = Field(..., min_length=3)
    password: str = Field(..., min_length=8)


class Token(BaseModel):
    """Schema for token response"""

    access_token: str
    token_type: str = "bearer"
    user: User


class TokenData(BaseModel):
    """Schema for token data"""

    user_id: int
    username: str

    pass


class UserInDB(UserInDBBase):
    """Schema for user in database with hashed password"""

    hashed_password: str
