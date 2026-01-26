# queue_manager.py

import json
import os
import time

QUEUE_PATH = r"T:\@@ 음악 폴더 정리용 에셋\Mp3Tag-Tools\queue.json"
LOCK_PATH = r"T:\@@ 음악 폴더 정리용 에셋\Mp3Tag-Tools\queue.lock"

def append_to_queue(file_path: str):
    """Add file path to queue."""
    os.makedirs(os.path.dirname(QUEUE_PATH), exist_ok=True)
    
    # Create queue file if it doesn't exist
    if not os.path.exists(QUEUE_PATH):
        queue = []
    else:
        try:
            with open(QUEUE_PATH, "r", encoding="utf-8") as f:
                queue = json.load(f)
        except:
            queue = []
    
    # Check for duplicates before adding
    if file_path not in queue:
        queue.append(file_path)
    
    # Save
    with open(QUEUE_PATH, "w", encoding="utf-8") as f:
        json.dump(queue, f, indent=2, ensure_ascii=False)

def try_become_master():
    """Try to become master process. Returns True on success, False on failure."""
    try:
        # Try to create lock file (exclusive)
        if os.path.exists(LOCK_PATH):
            return False
        
        # Create lock file
        os.makedirs(os.path.dirname(LOCK_PATH), exist_ok=True)
        with open(LOCK_PATH, "w", encoding="utf-8") as f:
            f.write(str(time.time()))
        return True
    except:
        return False

def get_queued_files():
    """Return all files in queue."""
    if not os.path.exists(QUEUE_PATH):
        return []
    
    try:
        with open(QUEUE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []

def clear_queue_and_lock():
    """Delete queue and lock files."""
    try:
        if os.path.exists(QUEUE_PATH):
            os.remove(QUEUE_PATH)
    except:
        pass
    
    try:
        if os.path.exists(LOCK_PATH):
            os.remove(LOCK_PATH)
    except:
        pass
