# music_tool.py
# Script registered as MP3Tag Tool
# Supports single and multiple files (Queue-based)

import sys
import os
import time
import tempfile

# Add current script directory to path
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from audio_file import AudioFile

# Queue and lock file paths (stored in temp folder)
QUEUE_FILE = os.path.join(tempfile.gettempdir(), "music_tool_queue.txt")
LOCK_FILE = os.path.join(tempfile.gettempdir(), "music_tool.lock")

# Queue stabilization settings
WAIT_INTERVAL = 0.3      # Check interval (seconds)
MAX_WAIT_TIME = 30.0     # Maximum wait time (seconds)
STABLE_COUNT = 3         # Number of consecutive stable checks before processing


def append_to_queue(file_path):
    """Add file path to queue"""
    with open(QUEUE_FILE, "a", encoding="utf-8") as f:
        f.write(file_path + "\n")


def try_become_master():
    """Try to become master process. Returns True on success"""
    try:
        # Create lock file if it doesn't exist and become master
        if not os.path.exists(LOCK_FILE):
            with open(LOCK_FILE, "w", encoding="utf-8") as f:
                f.write(str(os.getpid()))
            return True
        
        # Lock file exists, not master
        return False
    except:
        return False


def get_queued_files():
    """Get all file paths from queue"""
    if not os.path.exists(QUEUE_FILE):
        return []
    
    with open(QUEUE_FILE, "r", encoding="utf-8") as f:
        lines = f.readlines()
    
    # Remove duplicates while preserving order
    seen = set()
    files = []
    for line in lines:
        path = line.strip()
        if path and path not in seen:
            seen.add(path)
            files.append(path)
    
    return files


def clear_queue_and_lock():
    """Delete queue and lock files"""
    try:
        if os.path.exists(QUEUE_FILE):
            os.remove(QUEUE_FILE)
    except:
        pass
    
    try:
        if os.path.exists(LOCK_FILE):
            os.remove(LOCK_FILE)
    except:
        pass


def wait_for_queue_stable():
    """
    Wait until queue stabilizes (no new files added for a period).
    
    Returns:
        Number of files in queue when stable
    """
    start_time = time.time()
    last_count = 0
    stable_checks = 0
    
    while (time.time() - start_time) < MAX_WAIT_TIME:
        current_count = len(get_queued_files())
        
        if current_count == last_count:
            stable_checks += 1
            if stable_checks >= STABLE_COUNT:
                # Queue is stable, ready to process
                return current_count
        else:
            # New files added, reset stability counter
            stable_checks = 0
            last_count = current_count
            print(f"  Files in queue: {current_count}...")
        
        time.sleep(WAIT_INTERVAL)
    
    # Max wait time reached
    print(f"  Max wait time ({MAX_WAIT_TIME}s) reached")
    return len(get_queued_files())


def process_file(file_path: str, idx: int, total: int) -> AudioFile:
    """
    Process single file and output info
    
    Args:
        file_path: File path
        idx: Current index (starts from 1)
        total: Total file count
    
    Returns:
        AudioFile object
    """
    print(f"[{idx}/{total}] File Info")
    print("-" * 50)
    
    # Use AudioFile API
    audio = AudioFile(file_path)
    
    # Output file info
    fi = audio.file_info
    print(f"  Path: {fi.path}")
    print(f"  Filename: {fi.filename}")
    print(f"  Exists: {'Yes' if fi.exists else 'No'}")
    
    if not fi.exists:
        print(f"  [Error] File not found!")
        print()
        return audio
    
    print(f"  Extension: {fi.extension}")
    print(f"  Size: {fi.size_formatted}")
    print(f"  Format: {audio.format.value.upper()}")
    
    # Validity check
    if not audio.is_valid:
        print(f"  [Error] {audio.error}")
        print()
        return audio
    
    # Output audio info
    ai = audio.audio_info
    if ai:
        print()
        print("  [Audio Info]")
        if ai.length:
            print(f"    Duration: {ai.length_formatted} ({ai.length:.2f}s)")
        if ai.bitrate:
            print(f"    Bitrate: {ai.bitrate} kbps")
        if ai.sample_rate:
            print(f"    Sample Rate: {ai.sample_rate} Hz")
        if ai.channels:
            print(f"    Channels: {ai.channels}")
        if ai.bits_per_sample:
            print(f"    Bit Depth: {ai.bits_per_sample} bit")
    
    # Output tag info
    print()
    print("  [Tag Info]")
    
    # Main tags
    main_tags = [
        ("Title", audio.title),
        ("Artist", audio.artist),
        ("Album", audio.album),
        ("Album Artist", audio.albumartist),
        ("Year", audio.date),
        ("Genre", audio.genre),
        ("Track", audio.tracknumber),
        ("Disc", audio.discnumber),
        ("Composer", audio.composer),
        ("BPM", audio.bpm),
        ("Comment", audio.comment),
    ]
    
    for label, value in main_tags:
        if value:  # Only output if value exists
            print(f"    {label}: {value}")
    
    # Album art info
    album_art = audio.get_album_art()
    if album_art:
        print()
        print("  [Album Art]")
        print(f"    Type: {album_art.mime_type}")
        print(f"    Size: {len(album_art.data):,} bytes")
        if album_art.width and album_art.height:
            print(f"    Resolution: {album_art.width}x{album_art.height}")
    
    # All tags (for debugging, commented out)
    # all_tags = audio.get_all_tags()
    # if all_tags:
    #     print()
    #     print("  [All Tags]")
    #     for key, value in sorted(all_tags.items()):
    #         print(f"    {key}: {value}")
    
    print()
    return audio


def process_files(file_paths: list) -> list:
    """
    Process multiple files
    
    Args:
        file_paths: List of file paths
    
    Returns:
        List of AudioFile objects
    """
    audio_files = []
    
    for idx, fp in enumerate(file_paths, 1):
        audio = process_file(fp, idx, len(file_paths))
        audio_files.append(audio)
    
    return audio_files


def main():
    """Main function called from MP3Tag"""
    
    # Check file path
    if len(sys.argv) < 2:
        print("Error: File path not provided.")
        input("\nPress Enter to exit...")
        return
    
    # Extract file path
    file_path = sys.argv[1].strip().strip('"').strip("'")
    
    # 1) Add file to queue
    append_to_queue(file_path)
    
    # 2) Try to become master process
    is_master = try_become_master()
    
    if not is_master:
        # Not master, exit silently (no window)
        return
    
    # === Only master process executes from here ===
    
    # 3) Wait for queue to stabilize (no new files for ~0.9s)
    print("=" * 60)
    print("Music Tool - Reading File Info")
    print("=" * 60)
    print()
    print("Collecting files (waiting for queue to stabilize)...")
    file_count = wait_for_queue_stable()
    
    # 4) Get all files from queue
    files = get_queued_files()
    
    print(f"Total {len(files)} files collected")
    print("-" * 60)
    print()
    
    # 5) Process each file
    audio_files = process_files(files)
    
    # 6) Cleanup
    clear_queue_and_lock()
    
    # 7) Summary
    print("=" * 60)
    print("Processing Complete!")
    print(f"Total {len(audio_files)} files processed")
    
    valid_count = sum(1 for af in audio_files if af.is_valid)
    invalid_count = len(audio_files) - valid_count
    
    if invalid_count > 0:
        print(f"  - Success: {valid_count}")
        print(f"  - Failed: {invalid_count}")
    
    print("=" * 60)
    
    input("\nPress Enter to exit...")
    
    # Return AudioFile objects (can be used by other modules)
    return audio_files


if __name__ == "__main__":
    main()
