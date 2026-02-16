from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import Optional
from uuid import UUID


class LoginRequest(BaseModel):
    email: EmailStr = Field(..., description="The email address of the user")
    password: str = Field(..., description="The password of the user")

class LoginResponse(BaseModel):
    access_token: str = Field(..., description="The access token of the user")
    token_type: str = Field(..., description="The type of the token")

class SignupRequest(BaseModel):
    email: EmailStr = Field(..., description="The email address of the user")
    password: str = Field(..., min_length=6, description="The password of the user (minimum 6 characters)")
    name: Optional[str] = Field(None, max_length=255, description="Full name")

class SignupResponse(BaseModel):
    id: UUID = Field(..., description="The unique identifier of the user")
    name: Optional[str] = Field(None, description="Full name")
    email: EmailStr = Field(..., description="The email address of the user")
    created_at: datetime = Field(..., description="The timestamp of the user's creation")
    updated_at: datetime = Field(..., description="The timestamp of the user's last update")