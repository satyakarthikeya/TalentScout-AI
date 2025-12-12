"""LLM service for OpenRouter API integration."""
import httpx
import os
import asyncio
from typing import List, Dict
from backend.config import settings


class LLMService:
    """Wrapper for OpenRouter API."""
    
    def __init__(self):
        """Initialize LLM service with API credentials."""
        self.api_key = settings.openrouter_api_key
        self.model = settings.llm_model
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"
        self.max_retries = 3
        self.base_timeout = 30.0
    
    async def query(self, messages: List[Dict], system_prompt: str) -> str:
        """
        Query LLM asynchronously with retries.
        
        Args:
            messages: List of conversation messages with role and content
            system_prompt: System prompt to set context
            
        Returns:
            LLM response text or error message
        """
        if not self.api_key or self.api_key == "your_key_here":
            return "⚠️ API key not configured. Please set OPENROUTER_API_KEY in .env file."
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:8000",
            "X-Title": "TalentScout AI"
        }
        
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system_prompt}] + messages,
            "temperature": 0.7,
            "max_tokens": 500
        }
        
        async with httpx.AsyncClient() as client:
            for attempt in range(self.max_retries + 1):
                try:
                    resp = await client.post(
                        self.base_url, 
                        headers=headers, 
                        json=payload, 
                        timeout=self.base_timeout
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    
                    if 'choices' in data and len(data['choices']) > 0:
                        return data['choices'][0]['message']['content']
                    else:
                        return "❌ Received empty response from AI service."
                        
                except httpx.TimeoutException:
                    if attempt < self.max_retries:
                        wait_time = 2 ** attempt  # 1s, 2s, 4s
                        print(f"⚠️ Timeout. Retrying in {wait_time}s... (Attempt {attempt + 1}/{self.max_retries})")
                        await asyncio.sleep(wait_time)
                        continue
                    return "⏱️ Request timed out. The AI service is currently slow."
                    
                except httpx.HTTPStatusError as e:
                    status = e.response.status_code
                    if status == 401:
                        return "🔑 Invalid API key. Please check your OPENROUTER_API_KEY."
                    
                    # Retry on rate limits (429) or server errors (5xx)
                    if (status == 429 or status >= 500) and attempt < self.max_retries:
                        wait_time = 2 ** attempt
                        print(f"⚠️ API Error {status}. Retrying in {wait_time}s... (Attempt {attempt + 1}/{self.max_retries})")
                        await asyncio.sleep(wait_time)
                        continue
                        
                    if status == 429:
                        return "⚠️ Rate limit exceeded. Please wait a moment and try again."
                    else:
                        return f"❌ API error: {status}. Please try again."
                        
                except (httpx.ConnectError, httpx.NetworkError) as e:
                    if attempt < self.max_retries:
                        wait_time = 2 ** attempt
                        print(f"⚠️ Connection Error. Retrying in {wait_time}s... (Attempt {attempt + 1}/{self.max_retries})")
                        await asyncio.sleep(wait_time)
                        continue
                    return "❌ Network connection failed. Please check your internet connection."
                    
                except Exception as e:
                    print(f"❌ Unexpected error: {str(e)}")
                    return "❌ Unable to connect to AI service. Please try again later."
        
        return "❌ Unable to connect to AI service after multiple attempts."
