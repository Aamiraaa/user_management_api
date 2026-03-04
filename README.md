# User Management API

A production-ready RESTful API for user management built with FastAPI and Python 3.11.

## Features

- **User Registration** - Create accounts with secure password validation
- **JWT Authentication** - Stateless authentication with access and refresh tokens
- **User CRUD Operations** - Full create, read, update, delete functionality
- **Role-based Access Control** - Regular users and superusers with different permissions
- **Password Management** - Secure password change with current password verification
- **Input Validation** - Comprehensive validation at API boundary using Pydantic
- **Async Database** - Fully asynchronous database operations with SQLAlchemy 2.0
- **Structured Logging** - Meaningful log messages throughout the application
- **Comprehensive Tests** - Full test coverage with pytest

## Quick Start

### Prerequisites

- Python 3.11+
- pip

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd user_management_api

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env

# Run the application
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`

### API Documentation

- Swagger UI: `http://localhost:8000/api/v1/docs`
- ReDoc: `http://localhost:8000/api/v1/redoc`

## API Endpoints

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register new user |
| POST | `/api/v1/auth/login` | Login and get tokens |
| POST | `/api/v1/auth/refresh` | Refresh access token |
| GET | `/api/v1/auth/me` | Get current user profile |
| POST | `/api/v1/auth/logout` | Logout (discard tokens) |

### Users

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/api/v1/users` | List all users | Superuser |
| GET | `/api/v1/users/{id}` | Get user by ID | Own/Superuser |
| PATCH | `/api/v1/users/{id}` | Update user | Own/Superuser |
| DELETE | `/api/v1/users/{id}` | Delete user | Own/Superuser |
| POST | `/api/v1/users/{id}/change-password` | Change password | Own |
| POST | `/api/v1/users/{id}/deactivate` | Deactivate user | Superuser |
| POST | `/api/v1/users/{id}/activate` | Activate user | Superuser |

## Usage Examples

### Register a User

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "username": "johndoe",
    "password": "SecureP@ss123",
    "full_name": "John Doe"
  }'
```

### Login

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username_or_email": "johndoe",
    "password": "SecureP@ss123"
  }'
```

### Access Protected Endpoint

```bash
curl -X GET http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer <access_token>"
```

### Update Profile

```bash
curl -X PATCH http://localhost:8000/api/v1/users/<user_id> \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"full_name": "John Smith"}'
```

## Project Structure

```
user_management_api/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI application entry point
│   ├── api/
│   │   ├── deps.py          # Dependency injection
│   │   └── v1/
│   │       ├── auth.py      # Authentication routes
│   │       ├── users.py     # User management routes
│   │       └── router.py    # API router
│   ├── core/
│   │   ├── config.py        # Configuration from environment
│   │   ├── exceptions.py    # Custom exceptions
│   │   ├── logging.py       # Logging configuration
│   │   └── security.py      # Password hashing & JWT
│   ├── db/
│   │   └── session.py       # Database session management
│   ├── models/
│   │   └── user.py          # SQLAlchemy User model
│   ├── schemas/
│   │   ├── auth.py          # Auth request/response schemas
│   │   └── user.py          # User request/response schemas
│   └── services/
│       ├── auth_service.py  # Authentication logic
│       └── user_service.py  # User CRUD logic
├── tests/
│   └── test_api.py          # API tests
├── .env.example
├── .gitignore
├── docker-compose.yml
├── Dockerfile
├── pytest.ini
├── README.md
└── requirements.txt
```

## Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test class
pytest tests/test_api.py::TestAuthentication
```

## Docker

### Build and Run

```bash
# Build image
docker build -t user-management-api .

# Run container
docker run -p 8000:8000 user-management-api

# Or use docker-compose
docker-compose up --build
```

## Configuration

All configuration is done via environment variables. See `.env.example` for available options:

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | Database connection string | SQLite |
| `SECRET_KEY` | JWT signing key | (generate in production!) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime | 30 |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token lifetime | 7 |
| `BCRYPT_ROUNDS` | Password hashing rounds | 12 |
| `LOG_LEVEL` | Logging level | INFO |

### Production Checklist

1. ✅ Generate secure `SECRET_KEY`: `python -c "import secrets; print(secrets.token_hex(32))"`
2. ✅ Use PostgreSQL instead of SQLite
3. ✅ Set `DEBUG=false`
4. ✅ Configure proper CORS origins
5. ✅ Set up HTTPS/TLS
6. ✅ Implement rate limiting
7. ✅ Add monitoring/logging aggregation

## Security

- Passwords are hashed using bcrypt with configurable rounds
- JWT tokens with configurable expiration
- Input validation using Pydantic with strict patterns
- SQL injection prevention via SQLAlchemy ORM
- Role-based access control for sensitive operations

## License

MIT
