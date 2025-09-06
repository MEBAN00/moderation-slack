import httpx
import os
from typing import Optional
from app.schemas import NotificationData
from app.models import NotificationChannel, NotificationStatus
import json
from datetime import datetime

class NotificationService:
    def __init__(self):
        self.slack_webhook_url = os.getenv("SLACK_WEBHOOK_URL")
        self.slack_bot_token = os.getenv("SLACK_BOT_TOKEN")

    async def send_slack_notification(self, notification_data: NotificationData) -> bool:
        """Send notification to Slack"""
        try:
            # Determine message content based on classification
            if notification_data.classification.value in ["toxic", "harassment", "inappropriate"]:
                emoji = "🚨"
                color = "danger"
                urgency = "HIGH PRIORITY"
            elif notification_data.classification.value == "spam":
                emoji = "📧"
                color = "warning"
                urgency = "MEDIUM PRIORITY"
            else:
                emoji = "✅"
                color = "good"
                urgency = "LOW PRIORITY"

            # Create Slack message
            message = {
                "text": f"{emoji} Content Moderation Alert",
                "attachments": [
                    {
                        "color": color,
                        "fields": [
                            {
                                "title": "User Email",
                                "value": notification_data.user_email,
                                "short": True
                            },
                            {
                                "title": "Content Type",
                                "value": notification_data.content_type.value.title(),
                                "short": True
                            },
                            {
                                "title": "Classification",
                                "value": notification_data.classification.value.upper(),
                                "short": True
                            },
                            {
                                "title": "Confidence",
                                "value": f"{notification_data.confidence:.2%}",
                                "short": True
                            },
                            {
                                "title": "Urgency",
                                "value": urgency,
                                "short": True
                            }
                        ]
                    }
                ]
            }

            if notification_data.reasoning:
                message["attachments"][0]["fields"].append({
                    "title": "Reasoning",
                    "value": notification_data.reasoning,
                    "short": False
                })

            # Send to Slack
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.slack_webhook_url,
                    json=message,
                    timeout=10.0
                )
                response.raise_for_status()
                return True

        except Exception as e:
            print(f"Slack notification failed: {str(e)}")
            return False


    async def send_notification(self, notification_data: NotificationData, channel: NotificationChannel) -> bool:
        """Send notification via specified channel"""
        if channel == NotificationChannel.SLACK:
            return await self.send_slack_notification(notification_data)
        else:
            return False

    async def send_all_notifications(self, notification_data: NotificationData) -> dict:
        """Send notifications via all available channels"""
        results = {}
        
        # Send Slack notification if configured
        if self.slack_webhook_url:
            results["slack"] = await self.send_slack_notification(notification_data)
        
        return results
