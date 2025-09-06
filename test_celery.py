# Create a test file: test_celery.py
from app.tasks import process_moderation_task

# Test the task directly
result = process_moderation_task.delay(1, "text", "test content", "test@example.com")
print(f"Task ID: {result.id}")
print(f"Task state: {result.state}")