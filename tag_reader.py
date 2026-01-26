# tag_reader.py

from mutagen.easyid3 import EasyID3
from mutagen.flac import FLAC
from mutagen.oggvorbis import OggVorbis
from mutagen.wavpack import WavPack
from mutagen.mp4 import MP4
from mutagen import File

def read_tags(file_path: str) -> dict:
    """Read music file tags and return as dictionary."""
    result = {
        "title": "",
        "artist": "",
        "album": "",
        "date": "",
        "albumartist": ""
    }
    
    try:
        ext = file_path.lower().split('.')[-1]
        
        if ext == 'mp3':
            tags = EasyID3(file_path)
            result["title"] = tags.get('title', [''])[0] if tags.get('title') else ""
            result["artist"] = tags.get('artist', [''])[0] if tags.get('artist') else ""
            result["album"] = tags.get('album', [''])[0] if tags.get('album') else ""
            result["date"] = tags.get('date', [''])[0] if tags.get('date') else ""
            result["albumartist"] = tags.get('albumartist', [''])[0] if tags.get('albumartist') else ""
        
        elif ext == 'flac':
            tags = FLAC(file_path)
            result["title"] = tags.get('title', [''])[0] if tags.get('title') else ""
            result["artist"] = tags.get('artist', [''])[0] if tags.get('artist') else ""
            result["album"] = tags.get('album', [''])[0] if tags.get('album') else ""
            result["date"] = tags.get('date', [''])[0] if tags.get('date') else ""
            result["albumartist"] = tags.get('albumartist', [''])[0] if tags.get('albumartist') else ""
        
        elif ext == 'ogg':
            tags = OggVorbis(file_path)
            result["title"] = tags.get('title', [''])[0] if tags.get('title') else ""
            result["artist"] = tags.get('artist', [''])[0] if tags.get('artist') else ""
            result["album"] = tags.get('album', [''])[0] if tags.get('album') else ""
            result["date"] = tags.get('date', [''])[0] if tags.get('date') else ""
            result["albumartist"] = tags.get('albumartist', [''])[0] if tags.get('albumartist') else ""
        
        elif ext == 'm4a':
            tags = MP4(file_path)
            result["title"] = tags.get('\xa9nam', [''])[0] if tags.get('\xa9nam') else ""
            result["artist"] = tags.get('\xa9ART', [''])[0] if tags.get('\xa9ART') else ""
            result["album"] = tags.get('\xa9alb', [''])[0] if tags.get('\xa9alb') else ""
            result["date"] = tags.get('\xa9day', [''])[0] if tags.get('\xa9day') else ""
            result["albumartist"] = tags.get('aART', [''])[0] if tags.get('aART') else ""
        
        else:
            # Try generic mutagen File
            audio = File(file_path)
            if audio is not None and audio.tags:
                result["title"] = str(audio.tags.get('title', [''])[0]) if audio.tags.get('title') else ""
                result["artist"] = str(audio.tags.get('artist', [''])[0]) if audio.tags.get('artist') else ""
                result["album"] = str(audio.tags.get('album', [''])[0]) if audio.tags.get('album') else ""
                result["date"] = str(audio.tags.get('date', [''])[0]) if audio.tags.get('date') else ""
                result["albumartist"] = str(audio.tags.get('albumartist', [''])[0]) if audio.tags.get('albumartist') else ""
    
    except Exception as e:
        print(f"Error reading tags from {file_path}: {e}")
    
    return result
