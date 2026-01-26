# album_cache.py

import json
import os

CACHE_PATH = r"T:\@@ 음악 폴더 정리용 에셋\Mp3Tag-Tools\album_cache.json"

def load_cache():
    """Load cache file."""
    if not os.path.exists(CACHE_PATH):
        return {}
    
    try:
        with open(CACHE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

def save_cache(cache):
    """Save cache to file."""
    os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(cache, f, indent=2, ensure_ascii=False)

def get_cached_album(album_name: str):
    """Get cached normalization result by album name."""
    cache = load_cache()
    return cache.get(album_name)

def set_cached_album(album_name: str, normalized_data: dict):
    """Save album name and normalization result to cache."""
    cache = load_cache()
    cache[album_name] = normalized_data
    save_cache(cache)
