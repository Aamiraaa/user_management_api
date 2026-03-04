"""
Pydantic schemas for User data validation.
Handles input validation at the API boundary.
"""
import re
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


# Password validation regex
PASSWORD_REGEX = re.compile(
    r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$"
)

# Username validation regex (alphanumeric, underscores, 3-50 chars)
USERNAME_REGEX = re.compile(r"^[a-zA-Z0-9_]{3,50}$")


class UserBase(BaseModel):
    """Base schema with common user fields."""
    
    email: EmailStr = Field(
        ...,
        description="User's email address",
        examples=["user@example.com"]
    )
    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        description="Unique username (alphanumeric and underscores only)",
        examples=["john_doe"]
    )
    full_name: Optional[str] = Field(
        None,
        max_length=100,
        description="User's full name",
        examples=["John Doe"]
    )
    bio: Optional[str] = Field(
        None,
        max_length=500,
        description="User's biography"
    )
    
    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        if not USERNAME_REGEX.match(v):
            raise ValueError(
                "Username must be 3-50 characters and contain only "
                "letters, numbers, and underscores"
            )
        return v.lower()


class UserCreate(UserBase):
    """Schema for creating a new user."""
    
    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Password (min 8 chars, must include uppercase, lowercase, number, special char)",
        examples=["SecureP@ss123"]
    )
    
    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if not PASSWORD_REGEX.match(v):
            raise ValueError(
                "Password must be at least 8 characters and include: "
                "uppercase letter, lowercase letter, number, and special character (@$!%*?&)"
            )
        return v


class UserUpdate(BaseModel):
    """Schema for updating user profile (partial updates allowed)."""
    
    email: Optional[EmailStr] = Field(None, description="New email address")
    username: Optional[str] = Field(
        None,
        min_length=3,
        max_length=50,
        description="New username"
    )
    full_name: Optional[str] = Field(None, max_length=100)
    bio: Optional[str] = Field(None, max_length=500)
    
    @field_validator("username")
    @classmethod
    def validate_username(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not USERNAME_REGEX.match(v):
            raise ValueError(
                "Username must be 3-50 characters and contain only "
                "letters, numbers, and underscores"
            )
        return v.lower() if v else v


class PasswordChange(BaseModel):
    """Schema for changing password."""
    
    current_password: str = Field(..., description="Current password")
    new_password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="New password"
    )
    
    @field_validator("new_password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if not PASSWORD_REGEX.match(v):
            raise ValueError(
                "Password must be at least 8 characters and include: "
                "uppercase letter, lowercase letter, number, and special character (@$!%*?&)"
            )
        return v


class UserResponse(BaseModel):
    """Schema for user data in responses (excludes sensitive data)."""
    
    model_config = ConfigDict(from_attributes=True)
    
    id: str = Field(..., description="User's unique identifier")
    email: EmailStr
    username: str
    full_name: Optional[str] = None
    bio: Optional[str] = None
    is_active: bool
    is_verified: bool
    created_at: datetime
    updated_at: datetime
    last_login: Optional[datetime] = None


class UserListResponse(BaseModel):
    """Schema for paginated user list response."""
    
    users: list[UserResponse]
    total: int = Field(..., description="Total number of users")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Number of items per page")
    pages: int = Field(..., description="Total number of pages")
