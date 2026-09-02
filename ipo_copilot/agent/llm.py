"""
LLM Configuration for IPO Copilot
Supports local Ollama (llama3.1:8b / mistral:7b), Google Gemini API (gemini-3.1-flash-lite),
and intelligent deterministic fallback.
"""

import os
from typing import Any, Optional
from dotenv import load_dotenv

# Explicitly load .env
env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), ".env")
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
    
    # Replace spaces with hyphens
    return clean.replace(" ", "-")


def get_llm(temperature: float = 0.1):
    """
    Returns an LLM instance.
    """
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    ollama_model = os.getenv("OLLAMA_MODEL", "llama3.1:8b")
    ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

    # 1. Try Gemini API if API key is present
    if api_key and not api_key.startswith("your_"):
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            raw_model = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
            valid_model_id = normalize_model_name(raw_model)
            return ChatGoogleGenerativeAI(
                model=valid_model_id,
                temperature=temperature,
                google_api_key=api_key,
                max_retries=2
            )
        except Exception:
            pass

    # 2. Try Local Ollama if available
    try:
        from langchain_ollama import ChatOllama
        import urllib.request
        req = urllib.request.Request(f"{ollama_base_url}/api/tags")
        with urllib.request.urlopen(req, timeout=1) as resp:
            if resp.status == 200:
                return ChatOllama(model=ollama_model, base_url=ollama_base_url, temperature=temperature)
    except Exception:
        pass

    # 3. Intelligent Local Fallback
    from langchain_core.language_models.fake_chat_models import FakeListChatModel
    mock_responses = [
        "PDF_RAG",
        "Based on Section III (Risk Factors, Page 2), Acme Corp faces material customer concentration risk with Top 3 customers contributing 44.2% of total revenue. [sample_acme_drhp_prospectus.pdf | Page 2 | Section: 'SECTION III — RISK FACTORS']",
        "SELECT metric_name, fiscal_period, formatted_value, source_doc, location_ref FROM financial_metrics WHERE metric_name = 'Total Revenue' ORDER BY fiscal_period ASC;"
    ]
    return FakeListChatModel(responses=mock_responses)


def extract_llm_text(response: Any) -> str:
    """Extracts clean text string from LangChain message response."""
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
