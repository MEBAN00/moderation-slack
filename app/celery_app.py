from celery import Celery
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Use REDIS_URL for both broker and backend if available
REDIS_URL = os.getenv("REDIS_URL")
BROKER_URL = REDIS_URL if REDIS_URL else "memory://"
RESULT_BACKEND = REDIS_URL if REDIS_URL else "cache+memory://"

# Create Celery instance
celery_app = Celery(
    "content_moderation",
    broker=BROKER_URL,
    backend=RESULT_BACKEND,
    include=["app.tasks"]
)

# Configure Celery
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
)

# Optional: Configure periodic tasks
celery_app.conf.beat_schedule = {
    "cleanup-old-requests": {
        "task": "app.tasks.cleanup_old_requests",
        "schedule": 86400.0,  # Run daily
    },
}

if __name__ == "__main__":
    celery_app.start()
