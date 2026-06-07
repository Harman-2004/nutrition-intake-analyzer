import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


# Base properties shared across schemas
class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    daily_calorie_target: int = Field(default=2000, ge=500, le=10000)


# Properties to receive via API on creation
class UserCreate(UserBase):
    password: str = Field(..., min_length=6, max_length=128)


# Properties to receive via API on update
class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    password: Optional[str] = Field(None, min_length=6, max_length=128)
    daily_calorie_target: Optional[int] = Field(None, ge=500, le=10000)


# Shared properties stored in DB, returned by API
class UserOut(UserBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# Schema for login requests
class UserLogin(BaseModel):
    email: EmailStr
    password: str


# Schema for returning auth tokens
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# Schema for token payloads
class TokenPayload(BaseModel):
    sub: Optional[str] = None
