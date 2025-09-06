from celery import current_task
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select, delete
from datetime import datetime, timedelta
import os

from app.celery_app import celery_app
from app.models import ModerationRequest, ModerationResult, NotificationLog, ModerationStatus
from app.services.llm_service import LLMService
from app.services.notification_service import NotificationService
from app.schemas import NotificationData

# Import database settings
from app.database import settings

# Create async database session
async_engine = create_async_engine(
    settings.database_url.replace("postgresql://", "postgresql+asyncpg://")
)
AsyncSessionLocal = sessionmaker(async_engine, class_=AsyncSession, expire_on_commit=False)

# Initialize services
llm_service = LLMService()
notification_service = NotificationService()

@celery_app.task
def process_moderation_task(request_id: int, content_type: str, content: str, user_email: str):
    """Process moderation request asynchronously"""
    import asyncio
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from app.database import settings
    
    print(f"[INFO] Processing moderation request {request_id}...")
    
    # Create sync database session for Celery
    sync_engine = create_engine(settings.database_url)
    SyncSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=sync_engine)
    
    try:
        # Analyze content using LLM
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            analysis_result = loop.run_until_complete(llm_service.analyze_text(content))
        finally:
            loop.close()
        
        # Save to database using sync session
        with SyncSessionLocal() as session:
            # Update request status to processing
            result = session.execute(
                select(ModerationRequest).where(ModerationRequest.id == request_id)
            )
            moderation_request = result.scalar_one_or_none()
            if not moderation_request:
                print(f"[ERROR] Moderation request {request_id} not found in database")
                return {"status": "failed", "error": "Request not found"}
            
            moderation_request.status = ModerationStatus.PROCESSING
            session.commit()

            # Save analysis result
            from app.models import ModerationResult
            moderation_result = ModerationResult(
                request_id=request_id,
                classification=analysis_result.classification,
                confidence=analysis_result.confidence,
                reasoning=analysis_result.reasoning,
                llm_response=analysis_result.raw_response
            )
            session.add(moderation_result)

            # Update request status
            moderation_request.status = ModerationStatus.COMPLETED
            session.commit()

            # Send notifications if content is inappropriate
            if analysis_result.classification.value != "safe":
                print(f"[INFO] Sending Slack notification for {analysis_result.classification.value} content...")
                
                notification_data = NotificationData(
                    user_email=user_email,
                    content_type=content_type,
                    classification=analysis_result.classification,
                    confidence=analysis_result.confidence,
                    reasoning=analysis_result.reasoning
                )

                # Send notifications
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    notification_results = loop.run_until_complete(notification_service.send_all_notifications(notification_data))
                finally:
                    loop.close()
                
                # Log notification attempts
                from app.models import NotificationLog, NotificationChannel, NotificationStatus
                for channel, success in notification_results.items():
                    notification_log = NotificationLog(
                        request_id=request_id,
                        channel=NotificationChannel(channel),
                        status=NotificationStatus.SENT if success else NotificationStatus.FAILED,
                        sent_at=datetime.now() if success else None,
                        error_message=None if success else f"Failed to send {channel} notification"
                    )
                    session.add(notification_log)
                
                session.commit()
                print(f"[INFO] Notification sent: {success}")

        return {
            "status": "completed",
            "request_id": request_id,
            "classification": analysis_result.classification.value,
            "confidence": analysis_result.confidence
        }

    except Exception as e:
        print(f"[ERROR] Moderation processing failed: {str(e)}")
        # Update request status to failed
        with SyncSessionLocal() as session:
            result = session.execute(
                select(ModerationRequest).where(ModerationRequest.id == request_id)
            )
            moderation_request = result.scalar_one_or_none()
            if moderation_request:
                moderation_request.status = ModerationStatus.FAILED
                session.commit()
        
        raise e

@celery_app.task
def cleanup_old_requests():
    """Clean up old completed requests (older than 30 days)"""
    import asyncio
    
    async def _cleanup():
        async with AsyncSessionLocal() as session:
            try:
                # Delete requests older than 30 days
                cutoff_date = datetime.now() - timedelta(days=30)
                
                # Get old request IDs
                result = await session.execute(
                    select(ModerationRequest.id).where(
                        ModerationRequest.status == ModerationStatus.COMPLETED,
                        ModerationRequest.created_at < cutoff_date
                    )
                )
                old_request_ids = [row[0] for row in result.fetchall()]
                
                if old_request_ids:
                    # Delete related records
                    await session.execute(
                        delete(NotificationLog).where(NotificationLog.request_id.in_(old_request_ids))
                    )
                    await session.execute(
                        delete(ModerationResult).where(ModerationResult.request_id.in_(old_request_ids))
                    )
                    await session.execute(
                        delete(ModerationRequest).where(ModerationRequest.id.in_(old_request_ids))
                    )
                    
                    await session.commit()
                    return {"deleted_requests": len(old_request_ids)}
                
                return {"deleted_requests": 0}
                
            except Exception as e:
                print(f"Cleanup failed: {str(e)}")
                return {"error": str(e)}

    # Run the async function
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(_cleanup())
    finally:
        loop.close()

@celery_app.task
def send_notification_task(notification_data_dict: dict, channel: str):
    """Send notification asynchronously"""
    import asyncio
    
    async def _send():
        notification_data = NotificationData(**notification_data_dict)
        success = await notification_service.send_notification(
            notification_data, 
            channel
        )
        return {"success": success, "channel": channel}

    # Run the async function
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(_send())
    finally:
        loop.close()
