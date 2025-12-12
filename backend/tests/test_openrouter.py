import pytest
import os
from backend.services.llm_service import LLMService
from backend.config import settings

@pytest.mark.asyncio
async def test_openrouter_api_connection():
    """
    Test the connection to the OpenRouter API.
    This test verifies that the API key is valid and the service can receive a response.
    """
    # Check if API key is configured
    api_key = settings.openrouter_api_key
    if not api_key or api_key == "your_key_here":
        pytest.skip("OPENROUTER_API_KEY is not configured in .env")

    # Initialize service
    llm_service = LLMService()

    # Simple test message
    test_messages = [
        {"role": "user", "content": "Reply with exactly the word 'Working'."}
    ]
    system_prompt = "You are a helpful assistant."

    print(f"\nTesting OpenRouter with model: {llm_service.model}")

    # Call the API
    response = await llm_service.query(test_messages, system_prompt)

    # Print response for debugging
    print(f"API Response: {response}")

    # Assertions
    assert response is not None
    assert isinstance(response, str)
    assert len(response) > 0
    
    # Check for common error messages returned by the service
    error_prefixes = [
        " API key not configured",
        " Invalid API key",
        " API error",
        " Unable to connect"
    ]
    
    for error in error_prefixes:
        assert not response.startswith(error), f"API returned an error: {response}"

    # Optional: Check if the response contains the expected word
    # (Note: LLMs might be chatty, so we don't enforce exact match strictly unless temperature is 0)
    assert "Working" in response or "working" in response, f"Unexpected response content: {response}"
