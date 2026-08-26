"""
Gemini LLM Client Setup for LangGraph Agents
Configured to use gemini-3.1-flash-lite with robust response text parsing.
"""

import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.language_models.fake_chat_models import FakeListChatModel

# Load .env file explicitly
env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
if os.path.exists(env_path):
    load_dotenv(env_path)


def normalize_model_name(raw_name: str) -> str:
    """Maps human-readable model names to valid Gemini API model IDs."""
    if not raw_name:
        return "gemini-3.1-flash-lite"
    
    clean = raw_name.strip().lower()
    if "3.1" in clean or "flash-lite" in clean or "flash lite" in clean:
        return "gemini-3.1-flash-lite"
    elif "2.5" in clean:
        return "gemini-2.5-flash"
    elif "1.5" in clean:
        return "gemini-1.5-flash"
    elif "flash" in clean:
        return "gemini-3.1-flash-lite"
    
    return raw_name.strip()


def extract_text(response) -> str:
    """Extracts raw text string safely from LangChain / Gemini response objects."""
    if hasattr(response, "content"):
        content = response.content
    else:
        content = response

    if isinstance(content, str):
        return content
    elif isinstance(content, list):
        return "".join([
            item.get("text", "") if isinstance(item, dict) else str(item)
            for item in content
        ])
    return str(content)


def get_llm(model_name: str = None, temperature: float = 0.2):
    """
    Returns an initialized Gemini LLM instance using gemini-3.1-flash-lite.
    """
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")

    raw_model = model_name or os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
    valid_model_id = normalize_model_name(raw_model)

    if not api_key:
        print("[WARNING] GEMINI_API_KEY not found in environment. Using fallback offline mock mode.")
        mock_responses = [
            '{"plan_steps": ["Inspect dataset", "Run SQL aggregations", "Plot charts", "Compile presentation"]}',
            '[{"name": "content_distribution", "query": "SELECT type, COUNT(*) as count FROM data GROUP BY type"}]',
            '```python\n# plotting code\n```',
            '{"deck_title": "Executive Report", "slides": []}'
        ]
        return FakeListChatModel(responses=mock_responses)

    return ChatGoogleGenerativeAI(
        model=valid_model_id,
        temperature=temperature,
        google_api_key=api_key,
        max_retries=3,
        request_timeout=60
    )
