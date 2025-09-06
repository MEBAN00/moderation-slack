# Content Moderation Service

A comprehensive AI-powered content moderation service built with FastAPI that analyzes user-submitted content (text/images) for inappropriate material, stores results in a database, sends notifications via email/Slack, and provides analytics data.

## Features

- **AI-Powered Analysis**: Uses OpenAI GPT-4 or Google Gemini for content classification
- **Multi-Content Support**: Handles both text and image content
- **Real-time Notifications**: Sends alerts via Slack and email when inappropriate content is detected
- **Analytics Dashboard**: Provides detailed analytics and reporting
- **Async Processing**: Background task processing with Celery
- **RESTful API**: Clean, well-documented API endpoints
- **Database Storage**: PostgreSQL with proper schema and relationships

## Tech Stack

- **Backend**: FastAPI with async/await patterns
- **Database**: PostgreSQL with SQLAlchemy ORM
- **AI/ML**: OpenAI GPT-4, Google Gemini
- **Notifications**: Slack API
- **Background Tasks**: Celery with multiple broker options (Redis, RabbitMQ, PostgreSQL)
- **Containerization**: Docker & Docker Compose

## API Endpoints

### Content Moderation
- `POST /api/v1/moderate/text` - Moderate text content
- `POST /api/v1/moderate/image` - Moderate image content

### Analytics
- `GET /api/v1/analytics/summary?user=email@example.com` - Get user analytics

### Health Check
- `GET /health` - Service health status

## Database Schema

### Tables
- `moderation_requests` - Stores moderation requests
- `moderation_results` - Stores AI analysis results
- `notification_logs` - Tracks notification delivery

### Content Classifications
- `safe` - Appropriate content
- `toxic` - Toxic, harmful, or offensive content
- `spam` - Spam or promotional content
- `harassment` - Harassment, bullying, or threatening content
- `inappropriate` - Inappropriate but not clearly toxic content

## Quick Start

### Prerequisites
- Python 3.11+
- PostgreSQL 15+
- Message Broker (Redis, RabbitMQ, or use PostgreSQL)
- Docker & Docker Compose (optional)

### Installation

1. **Clone and setup**:
   ```bash
   git clone <repository-url>
   cd content-moderation-service
   python setup.py
   ```

2. **Configure environment**:
   ```bash
   cp env.example .env
   # Edit .env with your API keys
   ```

3. **Start services**:
   ```bash
   # Using Docker Compose (recommended)
   # Option 1: With Redis (default)
   docker-compose up -d
   
   # Option 2: With RabbitMQ
   docker-compose -f docker-compose-rabbitmq.yml up -d
   
   # Option 3: With PostgreSQL as broker (no additional services)
   docker-compose -f docker-compose-postgresql.yml up -d
   
   # Or manually
   # Start PostgreSQL and your chosen message broker
   # Run migrations: alembic upgrade head
   # Start app: uvicorn app.main:app --reload
   ```

### Environment Variables

```env
# Database
DATABASE_URL=postgresql://username:password@localhost:5432/content_moderation

# AI APIs
OPENAI_API_KEY=your_openai_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here

# Notifications
SLACK_BOT_TOKEN=xoxb-your-slack-bot-token
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/your/webhook/url

# Background Tasks (choose one)
# Option 1: Redis (default)
REDIS_URL=redis://localhost:6379/0

# Option 2: RabbitMQ
# CELERY_BROKER_URL=amqp://admin:password@localhost:5672//
# CELERY_RESULT_BACKEND=rpc://

# Option 3: PostgreSQL (uses same database)
# CELERY_BROKER_URL=sqla+postgresql://username:password@localhost:5432/content_moderation
# CELERY_RESULT_BACKEND=db+postgresql://username:password@localhost:5432/content_moderation

# Application
SECRET_KEY=your-secret-key-here
DEBUG=True
```

## Usage Examples

### Moderate Text Content

```bash
curl -X POST "http://localhost:8000/api/v1/moderate/text" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "text": "This is a test message for content moderation."
  }'
```

### Moderate Image Content

```bash
curl -X POST "http://localhost:8000/api/v1/moderate/image" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "image_data": "base64_encoded_image_data"
  }'
```

### Get Analytics

```bash
curl "http://localhost:8000/api/v1/analytics/summary?user=user@example.com"
```

## Development

### Running Tests
```bash
pytest
```

### Database Migrations
```bash
# Create migration
alembic revision --autogenerate -m "Description"

# Apply migrations
alembic upgrade head

# Rollback migration
alembic downgrade -1
```

### Background Tasks
```bash
# Start Celery worker
celery -A app.celery_app worker --loglevel=info

# Start Celery beat (scheduler)
celery -A app.celery_app beat --loglevel=info
```

## API Documentation

Once the service is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Message Broker Alternatives

The service supports multiple message brokers for Celery background tasks:

### 1. **Redis** (Default)
- **Pros**: Fast, simple setup, good for development
- **Cons**: Single point of failure, memory-based
- **Use**: `docker-compose up -d`

### 2. **RabbitMQ** (Recommended for Production)
- **Pros**: Robust, persistent, high availability
- **Cons**: More resource intensive
- **Use**: `docker-compose -f docker-compose-rabbitmq.yml up -d`

### 3. **PostgreSQL** (Minimal Dependencies)
- **Pros**: No additional services, uses existing database
- **Cons**: Not optimized for message queuing
- **Use**: `docker-compose -f docker-compose-postgresql.yml up -d`

### 4. **In-Memory** (Development Only)
- **Pros**: No external dependencies
- **Cons**: Not persistent, single process only
- **Use**: Set `CELERY_BROKER_URL=memory://` in `.env`

See `redis-alternatives.md` for detailed comparison and setup instructions.

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   FastAPI App   │    │   Celery Worker │    │   Notification  │
│                 │    │                 │    │    Services     │
│  - Text/Image   │───▶│  - LLM Analysis │───▶│  - Slack        │
│    Endpoints    │    │  - Background   │    │                 │
│                 │    │    Processing   │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   PostgreSQL    │    │ Message Broker  │    │   External APIs │
│                 │    │                 │    │                 │
│  - Requests     │    │  - Redis        │    │  - OpenAI       │
│  - Results      │    │  - RabbitMQ     │    │  - Gemini       │
│  - Notifications│    │  - PostgreSQL   │    │  - Slack        │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

MIT License - see LICENSE file for details.
