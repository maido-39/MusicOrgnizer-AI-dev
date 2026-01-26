# chatgpt_client.py
"""
OpenAI ChatGPT API Client
- Separates System Prompt and User Prompt for optimal responses
- Supports JSON response mode
- Includes retry logic
"""

import os
import json
import time
from typing import Optional, Union
from dotenv import load_dotenv
from openai import OpenAI
from album_cache import get_cached_album, set_cached_album

# Load .env file (relative to script directory)
_script_dir = os.path.dirname(os.path.abspath(__file__))
_env_path = os.path.join(_script_dir, ".env")
load_dotenv(_env_path)

# Initialize OpenAI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Default settings
DEFAULT_MODEL = "gpt-4o-mini"
DEFAULT_TEMPERATURE = 0.3
DEFAULT_MAX_RETRIES = 3
DEFAULT_RETRY_DELAY = 1.0  # seconds


def chat_completion(
    user_prompt: str,
    system_prompt: Optional[str] = None,
    model: str = DEFAULT_MODEL,
    temperature: float = DEFAULT_TEMPERATURE,
    json_mode: bool = False,
    max_retries: int = DEFAULT_MAX_RETRIES,
    retry_delay: float = DEFAULT_RETRY_DELAY,
) -> Optional[str]:
    """
    Call ChatGPT API and get a response.
    
    Args:
        user_prompt: User prompt (required)
        system_prompt: System prompt (optional)
        model: Model to use (default: gpt-4o-mini)
        temperature: Response creativity control (0.0~2.0, default: 0.3)
        json_mode: Enable JSON response mode
        max_retries: Maximum retry attempts
        retry_delay: Delay between retries (seconds)
    
    Returns:
        API response text, None on failure
    """
    # Build messages
    messages = []
    
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    
    messages.append({"role": "user", "content": user_prompt})
    
    # API call options
    api_kwargs = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
    }
    
    # JSON mode setting
    if json_mode:
        api_kwargs["response_format"] = {"type": "json_object"}
    
    # Retry logic
    last_error = None
    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(**api_kwargs)
            return response.choices[0].message.content
            
        except Exception as e:
            last_error = e
            if attempt < max_retries - 1:
                print(f"[API Error] Retry {attempt + 1}/{max_retries}: {e}")
                time.sleep(retry_delay * (attempt + 1))  # Exponential backoff
            else:
                print(f"[API Error] Max retries exceeded: {e}")
    
    return None


def chat_completion_json(
    user_prompt: str,
    system_prompt: Optional[str] = None,
    model: str = DEFAULT_MODEL,
    temperature: float = DEFAULT_TEMPERATURE,
    max_retries: int = DEFAULT_MAX_RETRIES,
) -> Optional[dict]:
    """
    Call ChatGPT API and get a JSON response.
    
    Args:
        user_prompt: User prompt (required)
        system_prompt: System prompt (optional, recommended to include JSON output instruction)
        model: Model to use
        temperature: Response creativity control
        max_retries: Maximum retry attempts
    
    Returns:
        Parsed JSON dict, None on failure
    """
    response_text = chat_completion(
        user_prompt=user_prompt,
        system_prompt=system_prompt,
        model=model,
        temperature=temperature,
        json_mode=True,
        max_retries=max_retries,
    )
    
    if response_text is None:
        return None
    
    try:
        return json.loads(response_text)
    except json.JSONDecodeError as e:
        print(f"[JSON Parse Error] {e}")
        # Try manual extraction if JSON mode fails
        return _extract_json_from_text(response_text)


def _extract_json_from_text(text: str) -> Optional[dict]:
    """
    Extract JSON from text. (fallback)
    """
    try:
        # Extract JSON from code block
        if "```json" in text:
            start = text.find("```json") + 7
            end = text.find("```", start)
            text = text[start:end].strip()
        elif "```" in text:
            start = text.find("```") + 3
            end = text.find("```", start)
            text = text[start:end].strip()
        
        return json.loads(text)
    except (json.JSONDecodeError, ValueError):
        return None


# ============================================================
# Album Metadata Normalization
# ============================================================

ALBUM_NORMALIZE_SYSTEM_PROMPT = """You are a music metadata normalization AI.
Your task is to normalize album metadata according to standard music industry conventions.

Rules:
- Remove extra spaces and trim whitespace
- Standardize artist names (proper capitalization, consistent naming)
- Format dates as YYYY (4-digit year only)
- Use consistent title case for album names
- Keep original language (don't translate)

Always respond with a valid JSON object containing these fields:
{
  "album": "normalized album name",
  "artist": "normalized artist name", 
  "date": "YYYY"
}"""


def normalize_album(raw_tags: dict) -> dict:
    """
    Normalize metadata at album level.
    Checks cache first, calls ChatGPT API if not found.
    
    Args:
        raw_tags: Original tag info (album, artist, date, etc.)
    
    Returns:
        Normalized tag dict
    """
    album = raw_tags.get("album", "")
    
    if not album:
        # Return original if no album name
        return raw_tags
    
    # 1) Check cache
    cached = get_cached_album(album)
    if cached is not None:
        print(f"[CACHE HIT] Album: {album}")
        return cached
    
    print(f"[API CALL] Album: {album}")
    
    # 2) Call ChatGPT API (System/User Prompt separated)
    user_prompt = f"Please normalize this album metadata:\n{json.dumps(raw_tags, ensure_ascii=False, indent=2)}"
    
    normalized = chat_completion_json(
        user_prompt=user_prompt,
        system_prompt=ALBUM_NORMALIZE_SYSTEM_PROMPT,
        temperature=0.2,  # Low temperature for consistency
    )
    
    if normalized is None:
        print("[Warning] API response failed, using original tags")
        normalized = raw_tags
    
    # 3) Save to cache
    set_cached_album(album, normalized)
    
    return normalized
