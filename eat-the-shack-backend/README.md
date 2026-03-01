# Eat The Shack Backend

A FastAPI backend application built with MVC (Model-View-Controller) architecture and async/await support.

## Project Structure

```
eat-the-shack-backend/
├── main.py                 # Application entry point
├── app/
│   ├── __init__.py
│   ├── api/               # API layer (Controllers)
│   │   ├── __init__.py
│   │   ├── deps.py        # Shared dependencies
│   │   └── v1/            # API version 1
│   │       ├── __init__.py
│   │       └── endpoints/ # API endpoints/routes
│   │           ├── __init__.py
│   │           ├── users.py
│   │           └── items.py
│   ├── core/              # Core configuration
│   │   ├── __init__.py
│   │   ├── config.py      # Application settings
│   │   └── security.py    # Security utilities
│   ├── db/                # Database configuration
│   │   ├── __init__.py
│   │   ├── base.py        # Base database model
│   │   ├── session.py     # Database session
│   │   └── init_db.py     # Database initialization
│   ├── models/            # Database models (SQLAlchemy)
│   │   ├── __init__.py
│   │   ├── user.py
│   │   └── item.py
│   ├── schemas/           # Pydantic schemas for validation
│   │   ├── __init__.py
│   │   ├── user.py
│   │   └── item.py
│   └── services/          # Business logic layer
│       ├── __init__.py
│       ├── user_service.py
│       └── item_service.py
├── pyproject.toml         # Project dependencies
├── .env.example           # Example environment variables
└── README.md             # This file
```

## Architecture

This project follows the MVC (Model-View-Controller) pattern:

- **Models** (`app/models/`): SQLAlchemy ORM models defining database structure
- **Views** (`app/api/v1/endpoints/`): FastAPI route handlers (controllers) with async/await
- **Controllers/Services** (`app/services/`): Async business logic layer between routes and models
- **Schemas** (`app/schemas/`): Pydantic models for request/response validation

## Features

- ✅ **Async/Await**: Full async support with AsyncSession and async database operations
- ✅ **MVC Architecture**: Clean separation of concerns with Models, Views, and Controllers
- ✅ **SQLAlchemy 2.0**: Modern async SQLAlchemy with select() queries
- ✅ **Type Safety**: Full type hints throughout the codebase
- ✅ **Auto Documentation**: Swagger UI and ReDoc automatically generated

## Getting Started

### Prerequisites

- Python 3.13+
- uv (Python package manager)

### Installation

1. Install dependencies:
```bash
uv sync
```

2. Copy the example environment file:
```bash
cp .env.example .env
```

3. Update the `.env` file with your configuration.

### Running the Application

Start the development server:
```bash
uv run python main.py
```

Or use uvicorn directly:
```bash
uv run uvicorn main:app --reload
```

The API will be available at:
- Main API: http://localhost:8000
- Interactive API docs: http://localhost:8000/api/v1/docs
- Alternative docs: http://localhost:8000/api/v1/redoc

## API Endpoints

### Users
- `GET /api/v1/users/` - Get all users
- `GET /api/v1/users/{user_id}` - Get user by ID
- `POST /api/v1/users/` - Create new user
- `PUT /api/v1/users/{user_id}` - Update user
- `DELETE /api/v1/users/{user_id}` - Delete user

### Items
- `GET /api/v1/items/` - Get all items
- `GET /api/v1/items/{item_id}` - Get item by ID
- `GET /api/v1/items/owner/{owner_id}` - Get items by owner
- `POST /api/v1/items/?owner_id={owner_id}` - Create new item
- `PUT /api/v1/items/{item_id}` - Update item
- `DELETE /api/v1/items/{item_id}` - Delete item

## Development

### Project Configuration

Configuration is managed through environment variables (see `.env.example`):

- `DATABASE_URL`: Database connection string (default: SQLite)
- `SECRET_KEY`: Secret key for JWT tokens
- `BACKEND_CORS_ORIGINS`: Allowed CORS origins
- `DEBUG`: Enable debug mode

### Database

The application uses SQLAlchemy ORM with SQLite by default. To use PostgreSQL:

1. Update `DATABASE_URL` in `.env`:
```
DATABASE_URL=postgresql://user:password@localhost:5432/dbname
```

2. Install PostgreSQL driver:
```bash
uv add psycopg2-binary
```

### Adding New Features

1. **Add a Model**: Create a new file in `app/models/`
2. **Add Schemas**: Create Pydantic schemas in `app/schemas/`
3. **Add Service**: Create business logic in `app/services/`
4. **Add Endpoints**: Create API routes in `app/api/v1/endpoints/`
5. **Register Router**: Add router to `app/api/v1/__init__.py`

## Testing

Run tests (once implemented):
```bash
uv run pytest
```

## Code Quality

Format code with Black:
```bash
uv run black .
```

Lint with Ruff:
```bash
uv run ruff check .
```

## License

This project is licensed under the MIT License.
