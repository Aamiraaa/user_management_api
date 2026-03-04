"""
Authentication schemas for login, tokens, and registration.
"""
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    """Schema for user login."""
    
    username_or_email: str = Field(
        ...,
        description="Username or email address",
        examples=["john_doe", "user@example.com"]
    )
    password: str = Field(
        ...,
        description="User's password"
    )


class TokenResponse(BaseModel):
    """Schema for token response after successful authentication."""
    
    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="JWT refresh token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: int = Field(..., description="Access token expiry in seconds")


class TokenRefreshRequest(BaseModel):
    """Schema for refreshing access token."""
    
    refresh_token: str = Field(..., description="Valid refresh token")


class TokenPayload(BaseModel):
    """Schema for decoded token payload."""
    
    sub: str = Field(..., description="Subject (user ID)")
    exp: int = Field(..., description="Expiration timestamp")
    iat: int = Field(..., description="Issued at timestamp")
    type: str = Field(..., description="Token type (access/refresh)")


class MessageResponse(BaseModel):
    """Generic message response."""
    
    message: str = Field(..., description="Response message")
    success: bool = Field(default=True, description="Operation success status")
