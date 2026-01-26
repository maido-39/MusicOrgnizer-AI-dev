# tag_writer.py

from mutagen.easyid3 import EasyID3
from mutagen.flac import FLAC
from mutagen.oggvorbis import OggVorbis
from mutagen.mp4 import MP4
from mutagen import File

def write_tags(file_path: str, tags: dict):
    """Update tags in music file."""
    try:
        ext = file_path.lower().split('.')[-1]
        
        if ext == 'mp3':
            audio = EasyID3(file_path)
            if tags.get('title'):
                audio['title'] = tags['title']
            if tags.get('artist'):
                audio['artist'] = tags['artist']
            if tags.get('album'):
                audio['album'] = tags['album']
            if tags.get('date'):
                audio['date'] = tags['date']
            if tags.get('albumartist'):
                audio['albumartist'] = tags['albumartist']
            audio.save()
        
        elif ext == 'flac':
            audio = FLAC(file_path)
            if tags.get('title'):
                audio['title'] = tags['title']
            if tags.get('artist'):
                audio['artist'] = tags['artist']
            if tags.get('album'):
                audio['album'] = tags['album']
            if tags.get('date'):
                audio['date'] = tags['date']
            if tags.get('albumartist'):
                audio['albumartist'] = tags['albumartist']
            audio.save()
        
        elif ext == 'ogg':
            audio = OggVorbis(file_path)
            if tags.get('title'):
                audio['title'] = tags['title']
            if tags.get('artist'):
                audio['artist'] = tags['artist']
            if tags.get('album'):
                audio['album'] = tags['album']
            if tags.get('date'):
                audio['date'] = tags['date']
            if tags.get('albumartist'):
                audio['albumartist'] = tags['albumartist']
            audio.save()
        
        elif ext == 'm4a':
            audio = MP4(file_path)
            if tags.get('title'):
                audio['\xa9nam'] = tags['title']
            if tags.get('artist'):
                audio['\xa9ART'] = tags['artist']
            if tags.get('album'):
                audio['\xa9alb'] = tags['album']
            if tags.get('date'):
                audio['\xa9day'] = tags['date']
            if tags.get('albumartist'):
                audio['aART'] = tags['albumartist']
            audio.save()
        
        else:
            # Try generic mutagen File
            audio = File(file_path)
            if audio is not None:
                if not audio.tags:
                    audio.add_tags()
                if tags.get('title'):
                    audio.tags['title'] = tags['title']
                if tags.get('artist'):
                    audio.tags['artist'] = tags['artist']
                if tags.get('album'):
                    audio.tags['album'] = tags['album']
                if tags.get('date'):
                    audio.tags['date'] = tags['date']
                if tags.get('albumartist'):
                    audio.tags['albumartist'] = tags['albumartist']
                audio.save()
    
    except Exception as e:
        print(f"Error writing tags to {file_path}: {e}")

