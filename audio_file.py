# audio_file.py
# Audio file read/write API Wrapper
# Based on mutagen library

import os
import re
from typing import Optional, Dict, List, Any, Union, Tuple
from dataclasses import dataclass, field
from enum import Enum


# ==================== Date Utilities ====================

class DateFormatter:
    """
    Date format normalization utility
    
    Converts various input formats to YYYY-MM-DD or YYYY format
    """
    
    # Supported input patterns
    PATTERNS = [
        # YYYY-MM-DD (standard)
        (r'^(\d{4})-(\d{1,2})-(\d{1,2})$', 'ymd', '-'),
        # YYYY/MM/DD
        (r'^(\d{4})/(\d{1,2})/(\d{1,2})$', 'ymd', '/'),
        # YYYY.MM.DD
        (r'^(\d{4})\.(\d{1,2})\.(\d{1,2})$', 'ymd', '.'),
        # YYYYMMDD
        (r'^(\d{4})(\d{2})(\d{2})$', 'ymd', ''),
        # YYYY-MM
        (r'^(\d{4})-(\d{1,2})$', 'ym', '-'),
        # YYYY/MM
        (r'^(\d{4})/(\d{1,2})$', 'ym', '/'),
        # YYYY.MM
        (r'^(\d{4})\.(\d{1,2})$', 'ym', '.'),
        # YYYY only
        (r'^(\d{4})$', 'y', ''),
        # DD-MM-YYYY
        (r'^(\d{1,2})-(\d{1,2})-(\d{4})$', 'dmy', '-'),
        # DD/MM/YYYY
        (r'^(\d{1,2})/(\d{1,2})/(\d{4})$', 'dmy', '/'),
        # DD.MM.YYYY
        (r'^(\d{1,2})\.(\d{1,2})\.(\d{4})$', 'dmy', '.'),
        # MM-DD-YYYY (US format) - ambiguous so placed last
        # (r'^(\d{1,2})-(\d{1,2})-(\d{4})$', 'mdy', '-'),
    ]
    
    @classmethod
    def parse(cls, date_str: str) -> Optional[Tuple[int, Optional[int], Optional[int]]]:
        """
        Parse date string
        
        Args:
            date_str: Date string
        
        Returns:
            (year, month, day) tuple or None
            month, day are None if not present
        """
        if not date_str:
            return None
        
        date_str = date_str.strip()
        
        for pattern, format_type, _ in cls.PATTERNS:
            match = re.match(pattern, date_str)
            if match:
                groups = match.groups()
                
                if format_type == 'y':
                    return (int(groups[0]), None, None)
                elif format_type == 'ym':
                    return (int(groups[0]), int(groups[1]), None)
                elif format_type == 'ymd':
                    return (int(groups[0]), int(groups[1]), int(groups[2]))
                elif format_type == 'dmy':
                    return (int(groups[2]), int(groups[1]), int(groups[0]))
                elif format_type == 'mdy':
                    return (int(groups[2]), int(groups[0]), int(groups[1]))
        
        return None
    
    @classmethod
    def validate(cls, year: int, month: Optional[int] = None, day: Optional[int] = None) -> bool:
        """
        Validate date
        
        Args:
            year: Year
            month: Month (1-12)
            day: Day (1-31)
        
        Returns:
            True if valid
        """
        # Validate year (1000-9999)
        if not (1000 <= year <= 9999):
            return False
        
        # Validate month
        if month is not None:
            if not (1 <= month <= 12):
                return False
        
        # Validate day
        if day is not None:
            if month is None:
                return False
            
            # Maximum days per month
            days_in_month = [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
            max_day = days_in_month[month - 1]
            
            # February leap year check
            if month == 2:
                is_leap = (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0)
                max_day = 29 if is_leap else 28
            
            if not (1 <= day <= max_day):
                return False
        
        return True
    
    @classmethod
    def format(cls, year: int, month: Optional[int] = None, day: Optional[int] = None) -> str:
        """
        Format as YYYY-MM-DD
        
        Args:
            year: Year
            month: Month
            day: Day
        
        Returns:
            Formatted string
        """
        if day is not None and month is not None:
            return f"{year:04d}-{month:02d}-{day:02d}"
        elif month is not None:
            return f"{year:04d}-{month:02d}"
        else:
            return f"{year:04d}"
    
    @classmethod
    def normalize(cls, date_str: str) -> str:
        """
        Normalize date string to YYYY-MM-DD format
        
        Args:
            date_str: Date string in various formats
        
        Returns:
            Normalized date string (returns original on failure)
        
        Examples:
            "2024" -> "2024"
            "2024-1-5" -> "2024-01-05"
            "2024/01/15" -> "2024-01-15"
            "15.01.2024" -> "2024-01-15"
            "20240115" -> "2024-01-15"
        """
        if not date_str:
            return ""
        
        parsed = cls.parse(date_str)
        if parsed is None:
            # Return original on parse failure
            return date_str
        
        year, month, day = parsed
        
        # Validate
        if not cls.validate(year, month, day):
            # Return original if invalid
            return date_str
        
        return cls.format(year, month, day)
    
    @classmethod
    def extract_year(cls, date_str: str) -> Optional[int]:
        """
        Extract year from date string
        
        Args:
            date_str: Date string
        
        Returns:
            Year (integer) or None
        """
        parsed = cls.parse(date_str)
        if parsed:
            return parsed[0]
        return None
    
    @classmethod
    def is_valid_format(cls, date_str: str) -> bool:
        """
        Check if date string is valid format
        
        Args:
            date_str: Date string
        
        Returns:
            True if valid
        """
        parsed = cls.parse(date_str)
        if parsed is None:
            return False
        return cls.validate(*parsed)


def normalize_date(date_str: str) -> str:
    """
    Normalize date string (convenience function)
    
    Args:
        date_str: Date string in various formats
    
    Returns:
        String normalized to YYYY-MM-DD format
    """
    return DateFormatter.normalize(date_str)


# ==================== Tag Value Utilities ====================

class TagSanitizer:
    """
    Tag value sanitization utility
    
    Handles empty values, None, and invalid formats
    """
    
    @staticmethod
    def sanitize_string(value: Any) -> str:
        """
        Safely convert to string
        
        Args:
            value: Any value
        
        Returns:
            Sanitized string (None or empty values become "")
        """
        if value is None:
            return ""
        
        if isinstance(value, (list, tuple)):
            # Use first element if list
            if len(value) == 0:
                return ""
            value = value[0]
        
        if isinstance(value, bytes):
            try:
                value = value.decode('utf-8', errors='ignore')
            except:
                return ""
        
        result = str(value).strip()
        
        # Remove "None" string
        if result.lower() == "none":
            return ""
        
        return result
    
    @staticmethod
    def sanitize_track_number(value: Any) -> str:
        """
        Normalize track/disc number
        
        Handles various formats:
        - "1" -> "1"
        - "01" -> "1"
        - "1/10" -> "1/10"
        - "01/10" -> "1/10"
        - "Track 1" -> "1"
        
        Args:
            value: Track number value
        
        Returns:
            Normalized track number
        """
        s = TagSanitizer.sanitize_string(value)
        if not s:
            return ""
        
        # "1/10" format
        match = re.match(r'^(\d+)\s*/\s*(\d+)$', s)
        if match:
            num, total = int(match.group(1)), int(match.group(2))
            return f"{num}/{total}"
        
        # "Track 1" or "Disc 2" format
        match = re.search(r'(\d+)', s)
        if match:
            return str(int(match.group(1)))
        
        return s
    
    @staticmethod
    def sanitize_bpm(value: Any) -> str:
        """
        Normalize BPM value
        
        Args:
            value: BPM value
        
        Returns:
            Normalized BPM (integer string)
        """
        s = TagSanitizer.sanitize_string(value)
        if not s:
            return ""
        
        # Extract numbers only (including decimal)
        match = re.search(r'(\d+(?:\.\d+)?)', s)
        if match:
            try:
                bpm = float(match.group(1))
                # Round BPM to integer
                return str(round(bpm))
            except:
                pass
        
        return ""
    
    @staticmethod
    def sanitize_genre(value: Any) -> str:
        """
        Normalize genre value
        
        Handles ID3v1 numeric genres (e.g., "(17)" -> "Rock")
        
        Args:
            value: Genre value
        
        Returns:
            Normalized genre
        """
        s = TagSanitizer.sanitize_string(value)
        if not s:
            return ""
        
        # ID3v1 genre mapping (partial)
        ID3V1_GENRES = {
            0: "Blues", 1: "Classic Rock", 2: "Country", 3: "Dance",
            4: "Disco", 5: "Funk", 6: "Grunge", 7: "Hip-Hop",
            8: "Jazz", 9: "Metal", 10: "New Age", 11: "Oldies",
            12: "Other", 13: "Pop", 14: "R&B", 15: "Rap",
            16: "Reggae", 17: "Rock", 18: "Techno", 19: "Industrial",
            20: "Alternative", 21: "Ska", 22: "Death Metal", 23: "Pranks",
            24: "Soundtrack", 25: "Euro-Techno", 26: "Ambient",
            27: "Trip-Hop", 28: "Vocal", 29: "Jazz+Funk", 30: "Fusion",
            31: "Trance", 32: "Classical", 33: "Instrumental", 34: "Acid",
            35: "House", 36: "Game", 37: "Sound Clip", 38: "Gospel",
            39: "Noise", 40: "AlternRock", 41: "Bass", 42: "Soul",
            43: "Punk", 44: "Space", 45: "Meditative", 46: "Instrumental Pop",
            47: "Instrumental Rock", 48: "Ethnic", 49: "Gothic",
            50: "Darkwave", 51: "Techno-Industrial", 52: "Electronic",
            53: "Pop-Folk", 54: "Eurodance", 55: "Dream", 56: "Southern Rock",
            57: "Comedy", 58: "Cult", 59: "Gangsta", 60: "Top 40",
            61: "Christian Rap", 62: "Pop/Funk", 63: "Jungle",
            64: "Native American", 65: "Cabaret", 66: "New Wave",
            67: "Psychadelic", 68: "Rave", 69: "Showtunes", 70: "Trailer",
            71: "Lo-Fi", 72: "Tribal", 73: "Acid Punk", 74: "Acid Jazz",
            75: "Polka", 76: "Retro", 77: "Musical", 78: "Rock & Roll",
            79: "Hard Rock",
        }
        
        # "(17)" or "(17)Rock" format
        match = re.match(r'^\((\d+)\)(.*)$', s)
        if match:
            genre_id = int(match.group(1))
            suffix = match.group(2).strip()
            
            if suffix:
                return suffix
            elif genre_id in ID3V1_GENRES:
                return ID3V1_GENRES[genre_id]
        
        return s
    
    @staticmethod
    def sanitize_boolean(value: Any) -> str:
        """
        Normalize boolean value (COMPILATION, etc.)
        
        Handles various formats:
        - True, "true", "1", "yes" -> "1"
        - False, "false", "0", "no", "" -> "0"
        
        Args:
            value: Boolean value
        
        Returns:
            "1" or "0"
        """
        if value is None:
            return ""
        
        # Already bool type
        if isinstance(value, bool):
            return "1" if value else "0"
        
        # Number type
        if isinstance(value, (int, float)):
            return "1" if value else "0"
        
        # String type
        s = TagSanitizer.sanitize_string(value).lower()
        
        if not s:
            return ""
        
        # Values interpreted as True
        if s in ("1", "true", "yes", "y", "on"):
            return "1"
        
        # Values interpreted as False
        if s in ("0", "false", "no", "n", "off"):
            return "0"
        
        # Otherwise empty value
        return ""
    
    @staticmethod
    def to_bool(value: Any) -> Optional[bool]:
        """
        Convert value to boolean
        
        Args:
            value: Any value
        
        Returns:
            True, False, or None (cannot convert)
        """
        sanitized = TagSanitizer.sanitize_boolean(value)
        if sanitized == "1":
            return True
        elif sanitized == "0":
            return False
        return None
    
    @staticmethod
    def is_empty(value: Any) -> bool:
        """
        Check if value is empty
        
        Args:
            value: Any value
        
        Returns:
            True if empty
        """
        if value is None:
            return True
        
        if isinstance(value, str):
            return value.strip() == "" or value.strip().lower() == "none"
        
        if isinstance(value, (list, tuple)):
            return len(value) == 0 or all(TagSanitizer.is_empty(v) for v in value)
        
        return False


class AudioFormat(Enum):
    """Supported audio formats"""
    MP3 = "mp3"
    FLAC = "flac"
    OGG = "ogg"
    M4A = "m4a"
    WAV = "wav"
    WMA = "wma"
    APE = "ape"
    UNKNOWN = "unknown"


@dataclass
class AudioInfo:
    """Audio technical information"""
    length: Optional[float] = None          # Duration (seconds)
    bitrate: Optional[int] = None           # Bitrate (kbps)
    sample_rate: Optional[int] = None       # Sample rate (Hz)
    channels: Optional[int] = None          # Channel count
    bits_per_sample: Optional[int] = None   # Bit depth
    
    @property
    def length_formatted(self) -> str:
        """Duration in mm:ss format"""
        if self.length is None:
            return ""
        minutes = int(self.length // 60)
        seconds = int(self.length % 60)
        return f"{minutes}:{seconds:02d}"
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "length": self.length,
            "length_formatted": self.length_formatted,
            "bitrate": self.bitrate,
            "sample_rate": self.sample_rate,
            "channels": self.channels,
            "bits_per_sample": self.bits_per_sample,
        }


@dataclass
class FileInfo:
    """File system information"""
    path: str
    filename: str
    extension: str
    size: Optional[int] = None
    exists: bool = False
    
    @property
    def size_formatted(self) -> str:
        """Human-readable file size"""
        if self.size is None:
            return ""
        size = self.size
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.2f} {unit}"
            size /= 1024.0
        return f"{size:.2f} TB"
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "path": self.path,
            "filename": self.filename,
            "extension": self.extension,
            "size": self.size,
            "size_formatted": self.size_formatted,
            "exists": self.exists,
        }


@dataclass
class AlbumArt:
    """Album art information"""
    data: bytes
    mime_type: str
    width: Optional[int] = None
    height: Optional[int] = None
    type: str = "front"  # front, back, etc.
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "mime_type": self.mime_type,
            "size": len(self.data),
            "width": self.width,
            "height": self.height,
            "type": self.type,
        }


class AudioFile:
    """
    Audio file read/write API
    
    Usage example:
        # Reading
        audio = AudioFile("song.mp3")
        print(audio.title)
        print(audio.artist)
        print(audio.get_all_tags())
        
        # Writing
        audio.title = "New Title"
        audio.set_tags({"artist": "New Artist", "album": "New Album"})
        audio.save()
    """
    
    # Common tags supported by EasyID3
    COMMON_TAGS = [
        "title",           # Title
        "artist",          # Artist
        "album",           # Album
        "albumartist",     # Album artist
        "date",            # Date/Year
        "genre",           # Genre
        "tracknumber",     # Track number
        "discnumber",      # Disc number
        "composer",        # Composer
        "lyricist",        # Lyricist
        "conductor",       # Conductor
        "organization",    # Label/Organization
        "copyright",       # Copyright
        "encodedby",       # Encoder
        "mood",            # Mood
        "bpm",             # BPM
        "compilation",     # Compilation album flag (boolean: "1" or "0")
        "language",        # Language
        "website",         # Website
        "comment",         # Comment
        "lyrics",          # Lyrics
        "isrc",            # ISRC
        "barcode",         # Barcode
        "catalognumber",   # Catalog number
        "media",           # Media type
        "replaygain_track_gain",  # ReplayGain
        "replaygain_track_peak",
        "replaygain_album_gain",
        "replaygain_album_peak",
    ]
    
    def __init__(self, file_path: str):
        """
        Initialize audio file
        
        Args:
            file_path: Audio file path
        """
        self._file_path = os.path.abspath(file_path)
        self._audio = None
        self._audio_raw = None  # easy=False version
        self._modified_tags: Dict[str, Any] = {}
        self._file_info: Optional[FileInfo] = None
        self._audio_info: Optional[AudioInfo] = None
        self._format: AudioFormat = AudioFormat.UNKNOWN
        self._error: Optional[str] = None
        
        self._load()
    
    def _load(self):
        """Load file"""
        # Collect file info
        self._file_info = FileInfo(
            path=self._file_path,
            filename=os.path.basename(self._file_path),
            extension=os.path.splitext(self._file_path)[1].lower(),
            exists=os.path.exists(self._file_path),
        )
        
        if self._file_info.exists:
            self._file_info.size = os.path.getsize(self._file_path)
        
        # Determine format
        ext = self._file_info.extension
        format_map = {
            ".mp3": AudioFormat.MP3,
            ".flac": AudioFormat.FLAC,
            ".ogg": AudioFormat.OGG,
            ".m4a": AudioFormat.M4A,
            ".mp4": AudioFormat.M4A,
            ".wav": AudioFormat.WAV,
            ".wma": AudioFormat.WMA,
            ".ape": AudioFormat.APE,
        }
        self._format = format_map.get(ext, AudioFormat.UNKNOWN)
        
        if not self._file_info.exists:
            self._error = "File does not exist"
            return
        
        # Load file with mutagen
        try:
            from mutagen import File
            
            # Easy mode (for common tag access)
            self._audio = File(self._file_path, easy=True)
            
            # Raw mode (for album art access, etc.)
            self._audio_raw = File(self._file_path, easy=False)
            
            if self._audio is None:
                self._error = "Unsupported audio format"
                return
            
            # Collect audio info
            self._load_audio_info()
            
        except ImportError:
            self._error = "mutagen library not installed. pip install mutagen"
        except Exception as e:
            self._error = str(e)
    
    def _load_audio_info(self):
        """Load audio technical information"""
        if self._audio is None or not hasattr(self._audio, 'info'):
            return
        
        info = self._audio.info
        self._audio_info = AudioInfo(
            length=getattr(info, 'length', None),
            bitrate=getattr(info, 'bitrate', None),
            sample_rate=getattr(info, 'sample_rate', None),
            channels=getattr(info, 'channels', None),
            bits_per_sample=getattr(info, 'bits_per_sample', None),
        )
    
    # ==================== Properties ====================
    
    @property
    def is_valid(self) -> bool:
        """Check if file is valid"""
        return self._audio is not None and self._error is None
    
    @property
    def error(self) -> Optional[str]:
        """Error message"""
        return self._error
    
    @property
    def file_info(self) -> FileInfo:
        """File system information"""
        return self._file_info
    
    @property
    def audio_info(self) -> Optional[AudioInfo]:
        """Audio technical information"""
        return self._audio_info
    
    @property
    def format(self) -> AudioFormat:
        """Audio format"""
        return self._format
    
    @property
    def path(self) -> str:
        """File path"""
        return self._file_path
    
    # ==================== Tag Read/Write (Property) ====================
    
    def _get_tag(self, tag_name: str, sanitize: bool = True) -> str:
        """
        Get tag value (internal use)
        
        Args:
            tag_name: Tag name
            sanitize: Whether to sanitize value (default: True)
        
        Returns:
            Tag value (may be empty string)
        """
        if self._audio is None:
            return ""
        
        # Return modified value if exists
        if tag_name in self._modified_tags:
            value = self._modified_tags[tag_name]
        else:
            try:
                value = self._audio.get(tag_name)
            except Exception:
                return ""
        
        # Basic sanitization
        result = TagSanitizer.sanitize_string(value)
        
        if not sanitize:
            return result
        
        # Tag-specific sanitization
        tag_lower = tag_name.lower()
        
        if tag_lower in ("tracknumber", "discnumber"):
            result = TagSanitizer.sanitize_track_number(result)
        elif tag_lower == "bpm":
            result = TagSanitizer.sanitize_bpm(result)
        elif tag_lower == "genre":
            result = TagSanitizer.sanitize_genre(result)
        
        return result
    
    def _set_tag(self, tag_name: str, value: Any):
        """
        Set tag value (internal use)
        
        Args:
            tag_name: Tag name
            value: Value to set (None, empty string allowed)
        """
        # Store empty string for None or empty values (for deletion)
        if TagSanitizer.is_empty(value):
            self._modified_tags[tag_name] = ""
        else:
            self._modified_tags[tag_name] = TagSanitizer.sanitize_string(value)
    
    # Main tags as Properties
    @property
    def title(self) -> str:
        return self._get_tag("title")
    
    @title.setter
    def title(self, value: str):
        self._set_tag("title", value)
    
    @property
    def artist(self) -> str:
        return self._get_tag("artist")
    
    @artist.setter
    def artist(self, value: str):
        self._set_tag("artist", value)
    
    @property
    def album(self) -> str:
        return self._get_tag("album")
    
    @album.setter
    def album(self, value: str):
        self._set_tag("album", value)
    
    @property
    def albumartist(self) -> str:
        return self._get_tag("albumartist")
    
    @albumartist.setter
    def albumartist(self, value: str):
        self._set_tag("albumartist", value)
    
    @property
    def date(self) -> str:
        return self._get_tag("date")
    
    @date.setter
    def date(self, value: str):
        # Normalize date format (YYYY-MM-DD)
        normalized = DateFormatter.normalize(value)
        self._set_tag("date", normalized)
    
    @property
    def date_raw(self) -> str:
        """Non-normalized original date value"""
        return self._get_tag("date")
    
    @property
    def year(self) -> str:
        """Extract year from date (YYYY)"""
        date_val = self._get_tag("date")
        extracted = DateFormatter.extract_year(date_val)
        return str(extracted) if extracted else date_val
    
    @year.setter
    def year(self, value: str):
        # Set year only (does not preserve existing month/day)
        self.date = value
    
    @property
    def year_int(self) -> Optional[int]:
        """Extract year from date as integer"""
        return DateFormatter.extract_year(self._get_tag("date"))
    
    @property
    def genre(self) -> str:
        return self._get_tag("genre")
    
    @genre.setter
    def genre(self, value: str):
        # Normalize genre (handle ID3v1 numeric format)
        normalized = TagSanitizer.sanitize_genre(value)
        self._set_tag("genre", normalized)
    
    @property
    def tracknumber(self) -> str:
        return self._get_tag("tracknumber")
    
    @tracknumber.setter
    def tracknumber(self, value: str):
        # Normalize track number ("01/10" -> "1/10")
        normalized = TagSanitizer.sanitize_track_number(value)
        self._set_tag("tracknumber", normalized)
    
    @property
    def track(self) -> int:
        """Track number as integer (excluding total tracks)"""
        tn = self._get_tag("tracknumber")
        if not tn:
            return 0
        # Get first number from "1/10" format
        match = re.match(r'^(\d+)', tn)
        return int(match.group(1)) if match else 0
    
    @property
    def total_tracks(self) -> int:
        """Total tracks (extracted from tracknumber)"""
        tn = self._get_tag("tracknumber")
        if not tn:
            return 0
        # Get second number from "1/10" format
        match = re.match(r'^\d+\s*/\s*(\d+)$', tn)
        return int(match.group(1)) if match else 0
    
    @property
    def discnumber(self) -> str:
        return self._get_tag("discnumber")
    
    @discnumber.setter
    def discnumber(self, value: str):
        # Normalize disc number
        normalized = TagSanitizer.sanitize_track_number(value)
        self._set_tag("discnumber", normalized)
    
    @property
    def disc(self) -> int:
        """Disc number as integer"""
        dn = self._get_tag("discnumber")
        if not dn:
            return 0
        match = re.match(r'^(\d+)', dn)
        return int(match.group(1)) if match else 0
    
    @property
    def composer(self) -> str:
        return self._get_tag("composer")
    
    @composer.setter
    def composer(self, value: str):
        self._set_tag("composer", value)
    
    @property
    def comment(self) -> str:
        return self._get_tag("comment")
    
    @comment.setter
    def comment(self, value: str):
        self._set_tag("comment", value)
    
    @property
    def lyrics(self) -> str:
        return self._get_tag("lyrics")
    
    @lyrics.setter
    def lyrics(self, value: str):
        self._set_tag("lyrics", value)
    
    @property
    def bpm(self) -> str:
        return self._get_tag("bpm")
    
    @bpm.setter
    def bpm(self, value: str):
        # Normalize BPM (numbers only)
        normalized = TagSanitizer.sanitize_bpm(value)
        self._set_tag("bpm", normalized)
    
    @property
    def bpm_int(self) -> int:
        """BPM as integer"""
        bpm_str = self._get_tag("bpm")
        if not bpm_str:
            return 0
        try:
            return int(float(bpm_str))
        except:
            return 0
    
    @property
    def compilation(self) -> str:
        """Compilation album flag ("1" or "0" or "")"""
        return self._get_tag("compilation")
    
    @compilation.setter
    def compilation(self, value: Any):
        # Normalize boolean value
        normalized = TagSanitizer.sanitize_boolean(value)
        self._set_tag("compilation", normalized)
    
    @property
    def is_compilation(self) -> bool:
        """Compilation album flag (boolean)"""
        return TagSanitizer.to_bool(self._get_tag("compilation")) == True
    
    @is_compilation.setter
    def is_compilation(self, value: bool):
        self.compilation = value
    
    # ==================== Tag API ====================
    
    def get_tag(self, tag_name: str) -> str:
        """
        Get specific tag value
        
        Args:
            tag_name: Tag name (e.g., "title", "artist", "album")
        
        Returns:
            Tag value (empty string if not found)
        """
        return self._get_tag(tag_name)
    
    def set_tag(self, tag_name: str, value: Any, normalize: bool = True):
        """
        Set specific tag value
        
        Args:
            tag_name: Tag name
            value: Value to set (None, empty value allowed)
            normalize: Whether to apply tag-specific normalization (default: True)
        """
        if normalize:
            value = self._normalize_tag_value(tag_name, value)
        
        self._set_tag(tag_name, value)
    
    def _normalize_tag_value(self, tag_name: str, value: Any) -> str:
        """
        Normalize tag value
        
        Args:
            tag_name: Tag name
            value: Original value
        
        Returns:
            Normalized value
        """
        tag_lower = tag_name.lower()
        
        # Boolean tags handled separately (empty string may be meaningful)
        if tag_lower == "compilation":
            return TagSanitizer.sanitize_boolean(value)
        
        # Basic string sanitization
        value = TagSanitizer.sanitize_string(value)
        
        if not value:
            return ""
        
        # Tag-specific normalization
        if tag_lower == "date":
            return DateFormatter.normalize(value)
        elif tag_lower in ("tracknumber", "discnumber"):
            return TagSanitizer.sanitize_track_number(value)
        elif tag_lower == "bpm":
            return TagSanitizer.sanitize_bpm(value)
        elif tag_lower == "genre":
            return TagSanitizer.sanitize_genre(value)
        
        return value
    
    def get_tags(self, tag_names: List[str]) -> Dict[str, str]:
        """
        Get multiple tag values
        
        Args:
            tag_names: List of tag names
        
        Returns:
            {tag_name: value} dictionary
        """
        return {name: self._get_tag(name) for name in tag_names}
    
    def set_tags(self, tags: Dict[str, Any], normalize: bool = True):
        """
        Set multiple tag values at once
        
        Args:
            tags: {tag_name: value} dictionary (None, empty values allowed)
            normalize: Whether to apply tag-specific normalization (default: True)
        """
        for name, value in tags.items():
            if normalize:
                value = self._normalize_tag_value(name, value)
            self._set_tag(name, value)
    
    def get_all_tags(self) -> Dict[str, str]:
        """
        Get all tags
        
        Returns:
            {tag_name: value} dictionary
        """
        if self._audio is None:
            return {}
        
        result = {}
        
        # Collect all tags available in Easy mode
        for tag_name in self.COMMON_TAGS:
            value = self._get_tag(tag_name)
            if value:  # Only if value exists
                result[tag_name] = value
        
        # Also check tags actually in the file
        try:
            for key in self._audio.keys():
                if key not in result:
                    value = self._get_tag(key)
                    if value:
                        result[key] = value
        except:
            pass
        
        return result
    
    def get_raw_tags(self) -> Dict[str, Any]:
        """
        Get raw tag data (format-specific original tags)
        
        Returns:
            Original tag dictionary
        """
        if self._audio_raw is None:
            return {}
        
        try:
            return dict(self._audio_raw.tags) if self._audio_raw.tags else {}
        except:
            return {}
    
    # ==================== Album Art ====================
    
    def get_album_art(self) -> Optional[AlbumArt]:
        """
        Get album art
        
        Returns:
            AlbumArt object or None
        """
        if self._audio_raw is None:
            return None
        
        try:
            # MP3 (ID3)
            if self._format == AudioFormat.MP3:
                from mutagen.id3 import ID3
                tags = self._audio_raw.tags
                if tags:
                    for key in tags.keys():
                        if key.startswith("APIC"):
                            apic = tags[key]
                            return AlbumArt(
                                data=apic.data,
                                mime_type=apic.mime,
                                type="front"
                            )
            
            # FLAC
            elif self._format == AudioFormat.FLAC:
                if hasattr(self._audio_raw, 'pictures') and self._audio_raw.pictures:
                    pic = self._audio_raw.pictures[0]
                    return AlbumArt(
                        data=pic.data,
                        mime_type=pic.mime,
                        width=pic.width,
                        height=pic.height,
                        type="front"
                    )
            
            # M4A/MP4
            elif self._format == AudioFormat.M4A:
                tags = self._audio_raw.tags
                if tags and "covr" in tags:
                    cover = tags["covr"][0]
                    mime = "image/jpeg" if cover.imageformat == 13 else "image/png"
                    return AlbumArt(
                        data=bytes(cover),
                        mime_type=mime,
                        type="front"
                    )
            
            # OGG
            elif self._format == AudioFormat.OGG:
                tags = self._audio_raw.tags
                if tags:
                    metadata_block_picture = tags.get("metadata_block_picture")
                    if metadata_block_picture:
                        import base64
                        from mutagen.flac import Picture
                        data = base64.b64decode(metadata_block_picture[0])
                        pic = Picture(data)
                        return AlbumArt(
                            data=pic.data,
                            mime_type=pic.mime,
                            width=pic.width,
                            height=pic.height,
                            type="front"
                        )
        except Exception as e:
            pass
        
        return None
    
    def set_album_art(self, image_data: bytes, mime_type: str = "image/jpeg"):
        """
        Set album art
        
        Args:
            image_data: Image binary data
            mime_type: MIME type (default: image/jpeg)
        """
        if self._audio_raw is None:
            return
        
        try:
            # MP3 (ID3)
            if self._format == AudioFormat.MP3:
                from mutagen.id3 import ID3, APIC
                
                # Remove existing APIC
                tags = self._audio_raw.tags
                if tags:
                    tags.delall("APIC")
                    tags.add(APIC(
                        encoding=3,
                        mime=mime_type,
                        type=3,  # Front cover
                        desc="Cover",
                        data=image_data
                    ))
            
            # FLAC
            elif self._format == AudioFormat.FLAC:
                from mutagen.flac import Picture
                
                pic = Picture()
                pic.data = image_data
                pic.mime = mime_type
                pic.type = 3  # Front cover
                
                self._audio_raw.clear_pictures()
                self._audio_raw.add_picture(pic)
            
            # M4A/MP4
            elif self._format == AudioFormat.M4A:
                from mutagen.mp4 import MP4Cover
                
                img_format = MP4Cover.FORMAT_JPEG if "jpeg" in mime_type else MP4Cover.FORMAT_PNG
                self._audio_raw.tags["covr"] = [MP4Cover(image_data, imageformat=img_format)]
        
        except Exception as e:
            pass
    
    def remove_album_art(self):
        """Remove album art"""
        if self._audio_raw is None:
            return
        
        try:
            if self._format == AudioFormat.MP3:
                tags = self._audio_raw.tags
                if tags:
                    tags.delall("APIC")
            
            elif self._format == AudioFormat.FLAC:
                self._audio_raw.clear_pictures()
            
            elif self._format == AudioFormat.M4A:
                if "covr" in self._audio_raw.tags:
                    del self._audio_raw.tags["covr"]
        except:
            pass
    
    def set_album_art_from_file(self, image_path: str) -> bool:
        """
        Set album art from image file (Front Cover)
        
        Args:
            image_path: Image file path (supports jpg, png, gif, webp)
        
        Returns:
            Success status
        """
        if not os.path.exists(image_path):
            return False
        
        # Determine MIME type
        ext = os.path.splitext(image_path)[1].lower()
        mime_map = {
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
            ".gif": "image/gif",
            ".webp": "image/webp",
            ".bmp": "image/bmp",
        }
        
        mime_type = mime_map.get(ext, "image/jpeg")
        
        try:
            with open(image_path, "rb") as f:
                image_data = f.read()
            
            self.set_album_art(image_data, mime_type)
            return True
        except Exception:
            return False
    
    def save_album_art_to_file(self, output_path: str) -> bool:
        """
        Save album art to file
        
        Args:
            output_path: Output file path
                        Extension added automatically based on MIME type if missing
        
        Returns:
            Success status
        """
        album_art = self.get_album_art()
        if album_art is None:
            return False
        
        # Add extension based on MIME type if missing
        _, ext = os.path.splitext(output_path)
        if not ext:
            ext_map = {
                "image/jpeg": ".jpg",
                "image/png": ".png",
                "image/gif": ".gif",
                "image/webp": ".webp",
                "image/bmp": ".bmp",
            }
            output_path += ext_map.get(album_art.mime_type, ".jpg")
        
        try:
            with open(output_path, "wb") as f:
                f.write(album_art.data)
            return True
        except Exception:
            return False
    
    def has_album_art(self) -> bool:
        """Check if album art exists"""
        return self.get_album_art() is not None
    
    def get_album_art_info(self) -> Optional[Dict[str, Any]]:
        """
        Get album art info only (excluding data)
        
        Returns:
            Album art info dictionary or None
        """
        album_art = self.get_album_art()
        if album_art is None:
            return None
        
        info = album_art.to_dict()
        
        # Try to analyze image size
        try:
            # Basic image size parsing without PIL
            data = album_art.data
            
            # JPEG
            if data[:2] == b'\xff\xd8':
                info["format"] = "JPEG"
                # JPEG size parsing is complex, skipped
            # PNG
            elif data[:8] == b'\x89PNG\r\n\x1a\n':
                info["format"] = "PNG"
                if len(data) >= 24:
                    width = int.from_bytes(data[16:20], 'big')
                    height = int.from_bytes(data[20:24], 'big')
                    info["width"] = width
                    info["height"] = height
            # GIF
            elif data[:6] in (b'GIF87a', b'GIF89a'):
                info["format"] = "GIF"
                if len(data) >= 10:
                    width = int.from_bytes(data[6:8], 'little')
                    height = int.from_bytes(data[8:10], 'little')
                    info["width"] = width
                    info["height"] = height
            # BMP
            elif data[:2] == b'BM':
                info["format"] = "BMP"
                if len(data) >= 26:
                    width = int.from_bytes(data[18:22], 'little')
                    height = abs(int.from_bytes(data[22:26], 'little', signed=True))
                    info["width"] = width
                    info["height"] = height
            # WebP
            elif data[:4] == b'RIFF' and data[8:12] == b'WEBP':
                info["format"] = "WebP"
        except Exception:
            pass
        
        return info
    
    @property
    def album_art_data(self) -> Optional[bytes]:
        """Album art binary data"""
        art = self.get_album_art()
        return art.data if art else None
    
    @property
    def album_art_mime_type(self) -> Optional[str]:
        """Album art MIME type"""
        art = self.get_album_art()
        return art.mime_type if art else None
    
    # ==================== Save ====================
    
    def save(self) -> bool:
        """
        Save changes
        
        Returns:
            Success status
        """
        if self._audio is None:
            return False
        
        try:
            # Apply modified tags
            for tag_name, value in self._modified_tags.items():
                if value:
                    self._audio[tag_name] = value
                elif tag_name in self._audio:
                    del self._audio[tag_name]
            
            # Save Easy tags
            self._audio.save()
            
            # Save Raw tags (album art, etc.)
            if self._audio_raw:
                self._audio_raw.save()
            
            self._modified_tags.clear()
            return True
        
        except Exception as e:
            self._error = str(e)
            return False
    
    def has_changes(self) -> bool:
        """Check if there are modifications"""
        return len(self._modified_tags) > 0
    
    # ==================== Utilities ====================
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert all info to dictionary
        
        Returns:
            Full info dictionary
        """
        result = {
            "file_info": self._file_info.to_dict() if self._file_info else {},
            "audio_info": self._audio_info.to_dict() if self._audio_info else {},
            "format": self._format.value,
            "is_valid": self.is_valid,
            "error": self._error,
            "tags": self.get_all_tags(),
        }
        
        # Album art info
        album_art = self.get_album_art()
        result["album_art"] = album_art.to_dict() if album_art else None
        
        return result
    
    def __repr__(self) -> str:
        return f"AudioFile('{self._file_path}', format={self._format.value}, valid={self.is_valid})"
    
    def __str__(self) -> str:
        if not self.is_valid:
            return f"AudioFile: {self._file_info.filename} (Invalid: {self._error})"
        return f"AudioFile: {self._file_info.filename} [{self.artist} - {self.title}]"


# ==================== Convenience Functions ====================

def read_audio_file(file_path: str) -> AudioFile:
    """
    Read audio file (convenience function)
    
    Args:
        file_path: File path
    
    Returns:
        AudioFile object
    """
    return AudioFile(file_path)


def read_audio_tags(file_path: str) -> Dict[str, str]:
    """
    Read all tags from audio file (convenience function)
    
    Args:
        file_path: File path
    
    Returns:
        Tag dictionary
    """
    audio = AudioFile(file_path)
    return audio.get_all_tags()


def write_audio_tags(file_path: str, tags: Dict[str, Any], normalize: bool = True) -> bool:
    """
    Write tags to audio file (convenience function)
    
    Args:
        file_path: File path
        tags: Tag dictionary (None, empty values allowed)
        normalize: Whether to apply tag-specific normalization (default: True)
    
    Returns:
        Success status
    """
    audio = AudioFile(file_path)
    audio.set_tags(tags, normalize=normalize)
    return audio.save()


# ==================== Album Art Convenience Functions ====================

def get_album_art(file_path: str) -> Optional[AlbumArt]:
    """
    Get album art from audio file (convenience function)
    
    Args:
        file_path: Audio file path
    
    Returns:
        AlbumArt object or None
    """
    audio = AudioFile(file_path)
    return audio.get_album_art()


def set_album_art(audio_path: str, image_path: str) -> bool:
    """
    Set album art on audio file (convenience function)
    
    Reads image file and sets it as Front Cover on the audio file.
    
    Args:
        audio_path: Audio file path
        image_path: Image file path
    
    Returns:
        Success status
    """
    audio = AudioFile(audio_path)
    if not audio.set_album_art_from_file(image_path):
        return False
    return audio.save()


def save_album_art(audio_path: str, output_path: str) -> bool:
    """
    Extract and save album art from audio file (convenience function)
    
    Args:
        audio_path: Audio file path
        output_path: Output image file path
    
    Returns:
        Success status
    """
    audio = AudioFile(audio_path)
    return audio.save_album_art_to_file(output_path)


def remove_album_art(audio_path: str) -> bool:
    """
    Remove album art from audio file (convenience function)
    
    Args:
        audio_path: Audio file path
    
    Returns:
        Success status
    """
    audio = AudioFile(audio_path)
    audio.remove_album_art()
    return audio.save()


def copy_album_art(source_path: str, target_path: str) -> bool:
    """
    Copy album art from one audio file to another (convenience function)
    
    Args:
        source_path: Source audio file path
        target_path: Target audio file path
    
    Returns:
        Success status
    """
    source = AudioFile(source_path)
    album_art = source.get_album_art()
    
    if album_art is None:
        return False
    
    target = AudioFile(target_path)
    target.set_album_art(album_art.data, album_art.mime_type)
    return target.save()
