"""
Comprehensive tests for the User Management API.
"""
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.security import create_access_token, get_password_hash
from app.db.session import Base, get_db
from app.main import app
from app.models.user import User

# Test database URL
TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"

# Create test engine
test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
test_session_maker = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False
)


async def override_get_db():
    """Override database dependency for tests."""
    async with test_session_maker() as session:
        try:
            yield session
        finally:
            await session.rollback()


# Override the dependency
app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="function")
async def setup_database():
    """Create and drop tables for each test."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client(setup_database):
    """Create async test client."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as ac:
        yield ac


@pytest.fixture
async def test_user(setup_database):
    """Create a test user in the database."""
    async with test_session_maker() as session:
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password=get_password_hash("TestP@ss123"),
            full_name="Test User",
            is_active=True,
            is_verified=True
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user


@pytest.fixture
async def superuser(setup_database):
    """Create a superuser in the database."""
    async with test_session_maker() as session:
        user = User(
            email="admin@example.com",
            username="admin",
            hashed_password=get_password_hash("AdminP@ss123"),
            full_name="Admin User",
            is_active=True,
            is_superuser=True,
            is_verified=True
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user


@pytest.fixture
def auth_headers(test_user):
    """Generate auth headers for test user."""
    token = create_access_token(subject=test_user.id)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def superuser_headers(superuser):
    """Generate auth headers for superuser."""
    token = create_access_token(subject=superuser.id)
    return {"Authorization": f"Bearer {token}"}


class TestHealthCheck:
    """Health check endpoint tests."""
    
    @pytest.mark.asyncio
    async def test_health_check(self, client):
        """Test health check returns healthy status."""
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data


class TestRegistration:
    """User registration tests."""
    
    @pytest.mark.asyncio
    async def test_register_success(self, client):
        """Test successful user registration."""
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "newuser@example.com",
                "username": "newuser",
                "password": "SecureP@ss123",
                "full_name": "New User"
            }
        )
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "newuser@example.com"
        assert data["username"] == "newuser"
        assert "id" in data
        assert "password" not in data
        assert "hashed_password" not in data
    
    @pytest.mark.asyncio
    async def test_register_duplicate_email(self, client, test_user):
        """Test registration fails with duplicate email."""
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": test_user.email,
                "username": "uniqueuser",
                "password": "SecureP@ss123"
            }
        )
        assert response.status_code == 409
    
    @pytest.mark.asyncio
    async def test_register_weak_password(self, client):
        """Test registration fails with weak password."""
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "newuser@example.com",
                "username": "newuser",
                "password": "weak"
            }
        )
        assert response.status_code == 422
    
    @pytest.mark.asyncio
    async def test_register_invalid_email(self, client):
        """Test registration fails with invalid email."""
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "invalid-email",
                "username": "newuser",
                "password": "SecureP@ss123"
            }
        )
        assert response.status_code == 422


class TestAuthentication:
    """Authentication tests."""
    
    @pytest.mark.asyncio
    async def test_login_success(self, client, test_user):
        """Test successful login."""
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "username_or_email": test_user.email,
                "password": "TestP@ss123"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
    
    @pytest.mark.asyncio
    async def test_login_with_username(self, client, test_user):
        """Test login with username instead of email."""
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "username_or_email": test_user.username,
                "password": "TestP@ss123"
            }
        )
        assert response.status_code == 200
        assert "access_token" in response.json()
    
    @pytest.mark.asyncio
    async def test_login_invalid_credentials(self, client, test_user):
        """Test login fails with wrong password."""
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "username_or_email": test_user.email,
                "password": "WrongP@ss123"
            }
        )
        assert response.status_code == 401
    
    @pytest.mark.asyncio
    async def test_login_nonexistent_user(self, client):
        """Test login fails for non-existent user."""
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "username_or_email": "nonexistent@example.com",
                "password": "AnyP@ss123"
            }
        )
        assert response.status_code == 401
    
    @pytest.mark.asyncio
    async def test_get_current_user(self, client, test_user, auth_headers):
        """Test getting current user profile."""
        response = await client.get(
            "/api/v1/auth/me",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_user.id
        assert data["email"] == test_user.email
    
    @pytest.mark.asyncio
    async def test_get_current_user_no_token(self, client):
        """Test getting current user fails without token."""
        response = await client.get("/api/v1/auth/me")
        assert response.status_code == 401


class TestTokenRefresh:
    """Token refresh tests."""
    
    @pytest.mark.asyncio
    async def test_refresh_token(self, client, test_user):
        """Test refreshing access token."""
        # First login to get tokens
        login_response = await client.post(
            "/api/v1/auth/login",
            json={
                "username_or_email": test_user.email,
                "password": "TestP@ss123"
            }
        )
        refresh_token = login_response.json()["refresh_token"]
        
        # Refresh the token
        response = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token}
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
    
    @pytest.mark.asyncio
    async def test_refresh_invalid_token(self, client):
        """Test refresh fails with invalid token."""
        response = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": "invalid_token"}
        )
        assert response.status_code == 401


class TestUserCRUD:
    """User CRUD operation tests."""
    
    @pytest.mark.asyncio
    async def test_get_own_profile(self, client, test_user, auth_headers):
        """Test user can get their own profile."""
        response = await client.get(
            f"/api/v1/users/{test_user.id}",
            headers=auth_headers
        )
        assert response.status_code == 200
        assert response.json()["id"] == test_user.id
    
    @pytest.mark.asyncio
    async def test_cannot_get_other_profile(self, client, test_user, superuser, auth_headers):
        """Test regular user cannot view other user's profile."""
        response = await client.get(
            f"/api/v1/users/{superuser.id}",
            headers=auth_headers
        )
        assert response.status_code == 403
    
    @pytest.mark.asyncio
    async def test_superuser_can_get_any_profile(self, client, test_user, superuser_headers):
        """Test superuser can view any profile."""
        response = await client.get(
            f"/api/v1/users/{test_user.id}",
            headers=superuser_headers
        )
        assert response.status_code == 200
    
    @pytest.mark.asyncio
    async def test_update_own_profile(self, client, test_user, auth_headers):
        """Test user can update their profile."""
        response = await client.patch(
            f"/api/v1/users/{test_user.id}",
            json={"full_name": "Updated Name"},
            headers=auth_headers
        )
        assert response.status_code == 200
        assert response.json()["full_name"] == "Updated Name"
    
    @pytest.mark.asyncio
    async def test_change_password(self, client, test_user, auth_headers):
        """Test user can change their password."""
        response = await client.post(
            f"/api/v1/users/{test_user.id}/change-password",
            json={
                "current_password": "TestP@ss123",
                "new_password": "NewSecureP@ss456"
            },
            headers=auth_headers
        )
        assert response.status_code == 200
    
    @pytest.mark.asyncio
    async def test_change_password_wrong_current(self, client, test_user, auth_headers):
        """Test password change fails with wrong current password."""
        response = await client.post(
            f"/api/v1/users/{test_user.id}/change-password",
            json={
                "current_password": "WrongP@ss123",
                "new_password": "NewSecureP@ss456"
            },
            headers=auth_headers
        )
        assert response.status_code == 400
    
    @pytest.mark.asyncio
    async def test_delete_own_account(self, client, test_user, auth_headers):
        """Test user can delete their own account."""
        response = await client.delete(
            f"/api/v1/users/{test_user.id}",
            headers=auth_headers
        )
        assert response.status_code == 204


class TestSuperuserOperations:
    """Superuser-only operation tests."""
    
    @pytest.mark.asyncio
    async def test_list_users(self, client, test_user, superuser_headers):
        """Test superuser can list all users."""
        response = await client.get(
            "/api/v1/users",
            headers=superuser_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "users" in data
        assert "total" in data
        assert data["total"] >= 1
    
    @pytest.mark.asyncio
    async def test_regular_user_cannot_list_users(self, client, auth_headers):
        """Test regular user cannot list all users."""
        response = await client.get(
            "/api/v1/users",
            headers=auth_headers
        )
        assert response.status_code == 403
    
    @pytest.mark.asyncio
    async def test_deactivate_user(self, client, test_user, superuser_headers):
        """Test superuser can deactivate a user."""
        response = await client.post(
            f"/api/v1/users/{test_user.id}/deactivate",
            headers=superuser_headers
        )
        assert response.status_code == 200
        assert response.json()["is_active"] is False
    
    @pytest.mark.asyncio
    async def test_activate_user(self, client, test_user, superuser_headers):
        """Test superuser can activate a user."""
        # First deactivate
        await client.post(
            f"/api/v1/users/{test_user.id}/deactivate",
            headers=superuser_headers
        )
        
        # Then activate
        response = await client.post(
            f"/api/v1/users/{test_user.id}/activate",
            headers=superuser_headers
        )
        assert response.status_code == 200
        assert response.json()["is_active"] is True


class TestInputValidation:
    """Input validation tests."""
    
    @pytest.mark.asyncio
    async def test_invalid_username_format(self, client):
        """Test registration fails with invalid username."""
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "user@example.com",
                "username": "user@name",  # Contains invalid character
                "password": "SecureP@ss123"
            }
        )
        assert response.status_code == 422
    
    @pytest.mark.asyncio
    async def test_username_too_short(self, client):
        """Test registration fails with short username."""
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "user@example.com",
                "username": "ab",  # Too short
                "password": "SecureP@ss123"
            }
        )
        assert response.status_code == 422
    
    @pytest.mark.asyncio
    async def test_pagination_params(self, client, superuser_headers):
        """Test pagination parameters are validated."""
        # Valid pagination
        response = await client.get(
            "/api/v1/users?page=1&page_size=10",
            headers=superuser_headers
        )
        assert response.status_code == 200
        
        # Invalid page
        response = await client.get(
            "/api/v1/users?page=0",
            headers=superuser_headers
        )
        assert response.status_code == 422
        
        # Page size too large
        response = await client.get(
            "/api/v1/users?page_size=200",
            headers=superuser_headers
        )
        assert response.status_code == 422
