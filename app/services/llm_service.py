import google.generativeai as genai
from typing import Optional
from app.schemas import LLMAnalysisResult
from app.models import ClassificationType
import json
import os

class LLMService:
    def __init__(self):
        # Try GEMINI_API_KEY first, then fallback to GOOGLE_API_KEY
        api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        genai.configure(api_key=api_key)
        self.gemini_model = genai.GenerativeModel('gemini-pro')


    async def analyze_text_gemini(self, text: str) -> LLMAnalysisResult:
        """Analyze text content using Google Gemini"""
        try:
            prompt = f"""Analyze this text for content moderation and classify it into one of these categories:
            - safe: Appropriate content
            - toxic: Toxic, harmful, or offensive language
            - spam: Spam or promotional content
            - harassment: Harassment, bullying, or threatening content
            - inappropriate: Inappropriate but not clearly toxic content
            
            Respond with a JSON object containing:
            - classification: one of the above categories
            - confidence: float between 0 and 1
            - reasoning: brief explanation of your decision
            
            Text to analyze: {text}"""
            
            response = await self.gemini_model.generate_content_async(prompt)
            content = response.text
            
            # Extract JSON from response
            start_idx = content.find('{')
            end_idx = content.rfind('}') + 1
            if start_idx != -1 and end_idx != 0:
                json_content = content[start_idx:end_idx]
                result = json.loads(json_content)
            else:
                raise ValueError("No valid JSON found in response")
            
            return LLMAnalysisResult(
                classification=ClassificationType(result["classification"]),
                confidence=float(result["confidence"]),
                reasoning=result["reasoning"],
                raw_response=content
            )
        except Exception as e:
            # Fallback to safe classification if analysis fails
            return LLMAnalysisResult(
                classification=ClassificationType.SAFE,
                confidence=0.5,
                reasoning=f"Analysis failed: {str(e)}",
                raw_response=""
            )

    async def analyze_text(self, text: str) -> LLMAnalysisResult:
        """Analyze text content using Gemini"""
        return await self.analyze_text_gemini(text)
