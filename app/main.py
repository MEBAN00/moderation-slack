from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List
import hashlib
import os
from datetime import datetime

from app.database import get_async_session
from app.models import ModerationRequest, ModerationResult, NotificationLog, ModerationStatus, ClassificationType, NotificationChannel, NotificationStatus
from app.schemas import (
    TextModerationRequest, ModerationRequestResponse, 
    ModerationResultResponse, AnalyticsSummary, NotificationData
)
from app.services.llm_service import LLMService
from app.services.notification_service import NotificationService

app = FastAPI(
    title="Content Moderation Service",
    description="AI-powered content moderation service with notifications and analytics",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
llm_service = LLMService()
notification_service = NotificationService()

def generate_content_hash(content: str) -> str:
    """Generate SHA-256 hash of content for deduplication"""
    return hashlib.sha256(content.encode()).hexdigest()


@app.post("/api/v1/moderate/text", response_model=ModerationRequestResponse)
async def moderate_text(
    request: TextModerationRequest,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_async_session)
):
    """Moderate text content"""
    try:
        # Generate content hash for deduplication
        content_hash = generate_content_hash(request.text)
        
        # Check if content was already processed
        result = await session.execute(
            select(ModerationRequest).where(
                ModerationRequest.content_hash == content_hash,
                ModerationRequest.content_type == "text"
            )
        )
        existing_request = result.scalar_one_or_none()
        
        if existing_request:
            # Return existing result
            results = await session.execute(
                select(ModerationResult).where(ModerationResult.request_id == existing_request.id)
            )
            moderation_results = results.scalars().all()
            
            return ModerationRequestResponse(
                id=existing_request.id,
                content_type=existing_request.content_type,
                status=existing_request.status,
                user_email=existing_request.user_email,
                created_at=existing_request.created_at,
                results=[
                    ModerationResultResponse(
                        id=result.id,
                        classification=result.classification,
                        confidence=result.confidence,
                        reasoning=result.reasoning,
                        created_at=result.created_at
                    ) for result in moderation_results
                ]
            )

        # Create new moderation request
        moderation_request = ModerationRequest(
            content_type="text",
            content_hash=content_hash,
            user_email=request.email,
            status=ModerationStatus.PENDING
        )
        session.add(moderation_request)
        await session.commit()
        await session.refresh(moderation_request)

        # Process in background using Celery
        from app.tasks import process_moderation_task
        process_moderation_task.delay(
            moderation_request.id,
            "text",
            request.text,
            request.email
        )

        return ModerationRequestResponse(
            id=moderation_request.id,
            content_type=moderation_request.content_type,
            status=moderation_request.status,
            user_email=moderation_request.user_email,
            created_at=moderation_request.created_at,
            results=[]
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Text moderation failed: {str(e)}"
        )


@app.get("/api/v1/analytics/summary", response_model=AnalyticsSummary)
async def get_analytics_summary(
    user: str,
    session: AsyncSession = Depends(get_async_session)
):
    """Get analytics summary for a user"""
    try:
        # Get all requests for the user
        requests_result = await session.execute(
            select(ModerationRequest).where(ModerationRequest.user_email == user)
        )
        user_requests = requests_result.scalars().all()

        if not user_requests:
            return AnalyticsSummary(
                user_email=user,
                total_requests=0,
                safe_content=0,
                inappropriate_content=0,
                toxic_content=0,
                spam_content=0,
                harassment_content=0,
                average_confidence=0.0,
                recent_requests=[]
            )

        # Get all results for these requests
        request_ids = [req.id for req in user_requests]
        results_query = await session.execute(
            select(ModerationResult).where(ModerationResult.request_id.in_(request_ids))
        )
        all_results = results_query.scalars().all()

        # Calculate statistics
        total_requests = len(user_requests)
        safe_content = len([r for r in all_results if r.classification == ClassificationType.SAFE])
        inappropriate_content = len([r for r in all_results if r.classification == ClassificationType.INAPPROPRIATE])
        toxic_content = len([r for r in all_results if r.classification == ClassificationType.TOXIC])
        spam_content = len([r for r in all_results if r.classification == ClassificationType.SPAM])
        harassment_content = len([r for r in all_results if r.classification == ClassificationType.HARASSMENT])
        
        average_confidence = sum(r.confidence for r in all_results) / len(all_results) if all_results else 0.0

        # Get recent requests (last 10)
        recent_requests = []
        for req in sorted(user_requests, key=lambda x: x.created_at, reverse=True)[:10]:
            req_results = [r for r in all_results if r.request_id == req.id]
            recent_requests.append(ModerationRequestResponse(
                id=req.id,
                content_type=req.content_type,
                status=req.status,
                user_email=req.user_email,
                created_at=req.created_at,
                results=[
                    ModerationResultResponse(
                        id=result.id,
                        classification=result.classification,
                        confidence=result.confidence,
                        reasoning=result.reasoning,
                        created_at=result.created_at
                    ) for result in req_results
                ]
            ))

        return AnalyticsSummary(
            user_email=user,
            total_requests=total_requests,
            safe_content=safe_content,
            inappropriate_content=inappropriate_content,
            toxic_content=toxic_content,
            spam_content=spam_content,
            harassment_content=harassment_content,
            average_confidence=average_confidence,
            recent_requests=recent_requests
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Analytics retrieval failed: {str(e)}"
        )

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
