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
        Boolean 값 정규화 (COMPILATION 등)
        
        다양한 형식을 처리:
        - True, "true", "1", "yes" -> "1"
        - False, "false", "0", "no", "" -> "0"
        
        Args:
            value: boolean 값
        
        Returns:
            "1" 또는 "0"
        """
        if value is None:
            return ""
        
        # 이미 bool 타입인 경우
        if isinstance(value, bool):
            return "1" if value else "0"
        
        # 숫자인 경우
        if isinstance(value, (int, float)):
            return "1" if value else "0"
        
        # 문자열인 경우
        s = TagSanitizer.sanitize_string(value).lower()
        
        if not s:
            return ""
        
        # True로 해석되는 값들
        if s in ("1", "true", "yes", "y", "on"):
            return "1"
        
        # False로 해석되는 값들
        if s in ("0", "false", "no", "n", "off"):
            return "0"
        
        # 그 외는 빈 값
        return ""
    
    @staticmethod
    def to_bool(value: Any) -> Optional[bool]:
        """
        값을 boolean으로 변환
        
        Args:
            value: 어떤 값
        
        Returns:
            True, False, 또는 None (변환 불가)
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
        값이 비어있는지 확인
        
        Args:
            value: 어떤 값
        
        Returns:
            비어있으면 True
        """
        if value is None:
            return True
        
        if isinstance(value, str):
            return value.strip() == "" or value.strip().lower() == "none"
        
        if isinstance(value, (list, tuple)):
            return len(value) == 0 or all(TagSanitizer.is_empty(v) for v in value)
        
        return False


class AudioFormat(Enum):
    """지원하는 오디오 포맷"""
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
    """오디오 기술 정보"""
    length: Optional[float] = None          # 길이 (초)
    bitrate: Optional[int] = None           # 비트레이트 (kbps)
    sample_rate: Optional[int] = None       # 샘플레이트 (Hz)
    channels: Optional[int] = None          # 채널 수
    bits_per_sample: Optional[int] = None   # 비트 깊이
    
    @property
    def length_formatted(self) -> str:
        """mm:ss 형식의 길이"""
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
    """파일 시스템 정보"""
    path: str
    filename: str
    extension: str
    size: Optional[int] = None
    exists: bool = False
    
    @property
    def size_formatted(self) -> str:
        """읽기 쉬운 파일 크기"""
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
    """앨범 아트 정보"""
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
    오디오 파일 읽기/쓰기 API
    
    사용 예시:
        # 읽기
        audio = AudioFile("song.mp3")
        print(audio.title)
        print(audio.artist)
        print(audio.get_all_tags())
        
        # 쓰기
        audio.title = "New Title"
        audio.set_tags({"artist": "New Artist", "album": "New Album"})
        audio.save()
    """
    
    # EasyID3에서 지원하는 공통 태그 목록
    COMMON_TAGS = [
        "title",           # 제목
        "artist",          # 아티스트
        "album",           # 앨범
        "albumartist",     # 앨범 아티스트
        "date",            # 날짜/연도
        "genre",           # 장르
        "tracknumber",     # 트랙 번호
        "discnumber",      # 디스크 번호
        "composer",        # 작곡가
        "lyricist",        # 작사가
        "conductor",       # 지휘자
        "organization",    # 레이블/조직
        "copyright",       # 저작권
        "encodedby",       # 인코더
        "mood",            # 분위기
        "bpm",             # BPM
        "compilation",     # 컴필레이션 앨범 여부 (boolean: "1" or "0")
        "language",        # 언어
        "website",         # 웹사이트
        "comment",         # 코멘트
        "lyrics",          # 가사
        "isrc",            # ISRC
        "barcode",         # 바코드
        "catalognumber",   # 카탈로그 번호
        "media",           # 미디어 타입
        "replaygain_track_gain",  # ReplayGain
        "replaygain_track_peak",
        "replaygain_album_gain",
        "replaygain_album_peak",
    ]
    
    def __init__(self, file_path: str):
        """
        오디오 파일 초기화
        
        Args:
            file_path: 오디오 파일 경로
        """
        self._file_path = os.path.abspath(file_path)
        self._audio = None
        self._audio_raw = None  # easy=False 버전
        self._modified_tags: Dict[str, Any] = {}
        self._file_info: Optional[FileInfo] = None
        self._audio_info: Optional[AudioInfo] = None
        self._format: AudioFormat = AudioFormat.UNKNOWN
        self._error: Optional[str] = None
        
        self._load()
    
    def _load(self):
        """파일 로드"""
        # 파일 정보 수집
        self._file_info = FileInfo(
            path=self._file_path,
            filename=os.path.basename(self._file_path),
            extension=os.path.splitext(self._file_path)[1].lower(),
            exists=os.path.exists(self._file_path),
        )
        
        if self._file_info.exists:
            self._file_info.size = os.path.getsize(self._file_path)
        
        # 포맷 결정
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
            self._error = "파일이 존재하지 않습니다"
            return
        
        # mutagen으로 파일 로드
        try:
            from mutagen import File
            
            # Easy 모드 (공통 태그 접근용)
            self._audio = File(self._file_path, easy=True)
            
            # Raw 모드 (앨범 아트 등 접근용)
            self._audio_raw = File(self._file_path, easy=False)
            
            if self._audio is None:
                self._error = "지원되지 않는 오디오 형식입니다"
                return
            
            # 오디오 정보 수집
            self._load_audio_info()
            
        except ImportError:
            self._error = "mutagen 라이브러리가 설치되지 않았습니다. pip install mutagen"
        except Exception as e:
            self._error = str(e)
    
    def _load_audio_info(self):
        """오디오 기술 정보 로드"""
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
        """파일이 유효한지 확인"""
        return self._audio is not None and self._error is None
    
    @property
    def error(self) -> Optional[str]:
        """에러 메시지"""
        return self._error
    
    @property
    def file_info(self) -> FileInfo:
        """파일 시스템 정보"""
        return self._file_info
    
    @property
    def audio_info(self) -> Optional[AudioInfo]:
        """오디오 기술 정보"""
        return self._audio_info
    
    @property
    def format(self) -> AudioFormat:
        """오디오 포맷"""
        return self._format
    
    @property
    def path(self) -> str:
        """파일 경로"""
        return self._file_path
    
    # ==================== 태그 읽기/쓰기 (Property) ====================
    
    def _get_tag(self, tag_name: str, sanitize: bool = True) -> str:
        """
        태그 값 가져오기 (내부용)
        
        Args:
            tag_name: 태그 이름
            sanitize: 값 정제 여부 (기본: True)
        
        Returns:
            태그 값 (빈 문자열 가능)
        """
        if self._audio is None:
            return ""
        
        # 수정된 값이 있으면 그것을 반환
        if tag_name in self._modified_tags:
            value = self._modified_tags[tag_name]
        else:
            try:
                value = self._audio.get(tag_name)
            except Exception:
                return ""
        
        # 기본 정제
        result = TagSanitizer.sanitize_string(value)
        
        if not sanitize:
            return result
        
        # 태그별 특수 정제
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
        태그 값 설정 (내부용)
        
        Args:
            tag_name: 태그 이름
            value: 설정할 값 (None, 빈 문자열 허용)
        """
        # None이나 빈 값은 빈 문자열로 저장 (삭제용)
        if TagSanitizer.is_empty(value):
            self._modified_tags[tag_name] = ""
        else:
            self._modified_tags[tag_name] = TagSanitizer.sanitize_string(value)
    
    # 주요 태그들을 Property로 제공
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
        # 날짜 포맷 정규화 (YYYY-MM-DD)
        normalized = DateFormatter.normalize(value)
        self._set_tag("date", normalized)
    
    @property
    def date_raw(self) -> str:
        """정규화되지 않은 원본 date 값"""
        return self._get_tag("date")
    
    @property
    def year(self) -> str:
        """date에서 연도만 추출 (YYYY)"""
        date_val = self._get_tag("date")
        extracted = DateFormatter.extract_year(date_val)
        return str(extracted) if extracted else date_val
    
    @year.setter
    def year(self, value: str):
        # 연도만 설정 (기존 월/일 정보 유지 안함)
        self.date = value
    
    @property
    def year_int(self) -> Optional[int]:
        """date에서 연도를 정수로 추출"""
        return DateFormatter.extract_year(self._get_tag("date"))
    
    @property
    def genre(self) -> str:
        return self._get_tag("genre")
    
    @genre.setter
    def genre(self, value: str):
        # 장르 정규화 (ID3v1 숫자 형식 처리)
        normalized = TagSanitizer.sanitize_genre(value)
        self._set_tag("genre", normalized)
    
    @property
    def tracknumber(self) -> str:
        return self._get_tag("tracknumber")
    
    @tracknumber.setter
    def tracknumber(self, value: str):
        # 트랙 번호 정규화 ("01/10" -> "1/10")
        normalized = TagSanitizer.sanitize_track_number(value)
        self._set_tag("tracknumber", normalized)
    
    @property
    def track(self) -> int:
        """트랙 번호를 정수로 (전체 트랙 수 제외)"""
        tn = self._get_tag("tracknumber")
        if not tn:
            return 0
        # "1/10" 형식에서 첫 번째 숫자만
        match = re.match(r'^(\d+)', tn)
        return int(match.group(1)) if match else 0
    
    @property
    def total_tracks(self) -> int:
        """전체 트랙 수 (tracknumber에서 추출)"""
        tn = self._get_tag("tracknumber")
        if not tn:
            return 0
        # "1/10" 형식에서 두 번째 숫자
        match = re.match(r'^\d+\s*/\s*(\d+)$', tn)
        return int(match.group(1)) if match else 0
    
    @property
    def discnumber(self) -> str:
        return self._get_tag("discnumber")
    
    @discnumber.setter
    def discnumber(self, value: str):
        # 디스크 번호 정규화
        normalized = TagSanitizer.sanitize_track_number(value)
        self._set_tag("discnumber", normalized)
    
    @property
    def disc(self) -> int:
        """디스크 번호를 정수로"""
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
        # BPM 정규화 (숫자만)
        normalized = TagSanitizer.sanitize_bpm(value)
        self._set_tag("bpm", normalized)
    
    @property
    def bpm_int(self) -> int:
        """BPM을 정수로"""
        bpm_str = self._get_tag("bpm")
        if not bpm_str:
            return 0
        try:
            return int(float(bpm_str))
        except:
            return 0
    
    @property
    def compilation(self) -> str:
        """컴필레이션 앨범 여부 ("1" 또는 "0" 또는 "")"""
        return self._get_tag("compilation")
    
    @compilation.setter
    def compilation(self, value: Any):
        # Boolean 값 정규화
        normalized = TagSanitizer.sanitize_boolean(value)
        self._set_tag("compilation", normalized)
    
    @property
    def is_compilation(self) -> bool:
        """컴필레이션 앨범 여부 (boolean)"""
        return TagSanitizer.to_bool(self._get_tag("compilation")) == True
    
    @is_compilation.setter
    def is_compilation(self, value: bool):
        self.compilation = value
    
    # ==================== 태그 API ====================
    
    def get_tag(self, tag_name: str) -> str:
        """
        특정 태그 값 가져오기
        
        Args:
            tag_name: 태그 이름 (예: "title", "artist", "album")
        
        Returns:
            태그 값 (없으면 빈 문자열)
        """
        return self._get_tag(tag_name)
    
    def set_tag(self, tag_name: str, value: Any, normalize: bool = True):
        """
        특정 태그 값 설정
        
        Args:
            tag_name: 태그 이름
            value: 설정할 값 (None, 빈 값 허용)
            normalize: 태그별 정규화 여부 (기본: True)
        """
        if normalize:
            value = self._normalize_tag_value(tag_name, value)
        
        self._set_tag(tag_name, value)
    
    def _normalize_tag_value(self, tag_name: str, value: Any) -> str:
        """
        태그 값을 정규화
        
        Args:
            tag_name: 태그 이름
            value: 원본 값
        
        Returns:
            정규화된 값
        """
        tag_lower = tag_name.lower()
        
        # Boolean 태그는 별도 처리 (빈 문자열도 의미 있을 수 있음)
        if tag_lower == "compilation":
            return TagSanitizer.sanitize_boolean(value)
        
        # 기본 문자열 정제
        value = TagSanitizer.sanitize_string(value)
        
        if not value:
            return ""
        
        # 태그별 정규화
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
        여러 태그 값 가져오기
        
        Args:
            tag_names: 태그 이름 리스트
        
        Returns:
            {태그이름: 값} 딕셔너리
        """
        return {name: self._get_tag(name) for name in tag_names}
    
    def set_tags(self, tags: Dict[str, Any], normalize: bool = True):
        """
        여러 태그 값 한번에 설정
        
        Args:
            tags: {태그이름: 값} 딕셔너리 (None, 빈 값 허용)
            normalize: 태그별 정규화 여부 (기본: True)
        """
        for name, value in tags.items():
            if normalize:
                value = self._normalize_tag_value(name, value)
            self._set_tag(name, value)
    
    def get_all_tags(self) -> Dict[str, str]:
        """
        모든 태그 가져오기
        
        Returns:
            {태그이름: 값} 딕셔너리
        """
        if self._audio is None:
            return {}
        
        result = {}
        
        # Easy 모드에서 사용 가능한 모든 태그 수집
        for tag_name in self.COMMON_TAGS:
            value = self._get_tag(tag_name)
            if value:  # 값이 있는 것만
                result[tag_name] = value
        
        # 실제로 파일에 있는 태그도 확인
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
        Raw 태그 데이터 가져오기 (포맷별 원본 태그)
        
        Returns:
            원본 태그 딕셔너리
        """
        if self._audio_raw is None:
            return {}
        
        try:
            return dict(self._audio_raw.tags) if self._audio_raw.tags else {}
        except:
            return {}
    
    # ==================== 앨범 아트 ====================
    
    def get_album_art(self) -> Optional[AlbumArt]:
        """
        앨범 아트 가져오기
        
        Returns:
            AlbumArt 객체 또는 None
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
        앨범 아트 설정
        
        Args:
            image_data: 이미지 바이너리 데이터
            mime_type: MIME 타입 (기본: image/jpeg)
        """
        if self._audio_raw is None:
            return
        
        try:
            # MP3 (ID3)
            if self._format == AudioFormat.MP3:
                from mutagen.id3 import ID3, APIC
                
                # 기존 APIC 제거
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
        """앨범 아트 제거"""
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
        이미지 파일에서 앨범 아트 설정 (Front Cover)
        
        Args:
            image_path: 이미지 파일 경로 (jpg, png, gif, webp 지원)
        
        Returns:
            성공 여부
        """
        if not os.path.exists(image_path):
            return False
        
        # MIME 타입 결정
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
        앨범 아트를 파일로 저장
        
        Args:
            output_path: 저장할 파일 경로
                        확장자 없으면 MIME 타입에 따라 자동 추가
        
        Returns:
            성공 여부
        """
        album_art = self.get_album_art()
        if album_art is None:
            return False
        
        # 확장자가 없으면 MIME 타입에 따라 추가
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
        """앨범 아트가 있는지 확인"""
        return self.get_album_art() is not None
    
    def get_album_art_info(self) -> Optional[Dict[str, Any]]:
        """
        앨범 아트 정보만 가져오기 (데이터 제외)
        
        Returns:
            앨범 아트 정보 딕셔너리 또는 None
        """
        album_art = self.get_album_art()
        if album_art is None:
            return None
        
        info = album_art.to_dict()
        
        # 이미지 크기 분석 시도
        try:
            # PIL 없이 기본적인 이미지 크기 파싱
            data = album_art.data
            
            # JPEG
            if data[:2] == b'\xff\xd8':
                info["format"] = "JPEG"
                # JPEG 크기 파싱은 복잡하므로 생략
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
        """앨범 아트 바이너리 데이터"""
        art = self.get_album_art()
        return art.data if art else None
    
    @property
    def album_art_mime_type(self) -> Optional[str]:
        """앨범 아트 MIME 타입"""
        art = self.get_album_art()
        return art.mime_type if art else None
    
    # ==================== 저장 ====================
    
    def save(self) -> bool:
        """
        변경사항 저장
        
        Returns:
            성공 여부
        """
        if self._audio is None:
            return False
        
        try:
            # 수정된 태그 적용
            for tag_name, value in self._modified_tags.items():
                if value:
                    self._audio[tag_name] = value
                elif tag_name in self._audio:
                    del self._audio[tag_name]
            
            # Easy 태그 저장
            self._audio.save()
            
            # Raw 태그 저장 (앨범 아트 등)
            if self._audio_raw:
                self._audio_raw.save()
            
            self._modified_tags.clear()
            return True
        
        except Exception as e:
            self._error = str(e)
            return False
    
    def has_changes(self) -> bool:
        """변경사항이 있는지 확인"""
        return len(self._modified_tags) > 0
    
    # ==================== 유틸리티 ====================
    
    def to_dict(self) -> Dict[str, Any]:
        """
        모든 정보를 딕셔너리로 변환
        
        Returns:
            전체 정보 딕셔너리
        """
        result = {
            "file_info": self._file_info.to_dict() if self._file_info else {},
            "audio_info": self._audio_info.to_dict() if self._audio_info else {},
            "format": self._format.value,
            "is_valid": self.is_valid,
            "error": self._error,
            "tags": self.get_all_tags(),
        }
        
        # 앨범 아트 정보
        album_art = self.get_album_art()
        result["album_art"] = album_art.to_dict() if album_art else None
        
        return result
    
    def __repr__(self) -> str:
        return f"AudioFile('{self._file_path}', format={self._format.value}, valid={self.is_valid})"
    
    def __str__(self) -> str:
        if not self.is_valid:
            return f"AudioFile: {self._file_info.filename} (Invalid: {self._error})"
        return f"AudioFile: {self._file_info.filename} [{self.artist} - {self.title}]"


# ==================== 편의 함수 ====================

def read_audio_file(file_path: str) -> AudioFile:
    """
    오디오 파일 읽기 (편의 함수)
    
    Args:
        file_path: 파일 경로
    
    Returns:
        AudioFile 객체
    """
    return AudioFile(file_path)


def read_audio_tags(file_path: str) -> Dict[str, str]:
    """
    오디오 파일의 모든 태그 읽기 (편의 함수)
    
    Args:
        file_path: 파일 경로
    
    Returns:
        태그 딕셔너리
    """
    audio = AudioFile(file_path)
    return audio.get_all_tags()


def write_audio_tags(file_path: str, tags: Dict[str, Any], normalize: bool = True) -> bool:
    """
    오디오 파일에 태그 쓰기 (편의 함수)
    
    Args:
        file_path: 파일 경로
        tags: 태그 딕셔너리 (None, 빈 값 허용)
        normalize: 태그별 정규화 여부 (기본: True)
    
    Returns:
        성공 여부
    """
    audio = AudioFile(file_path)
    audio.set_tags(tags, normalize=normalize)
    return audio.save()


# ==================== 앨범 아트 편의 함수 ====================

def get_album_art(file_path: str) -> Optional[AlbumArt]:
    """
    오디오 파일에서 앨범 아트 가져오기 (편의 함수)
    
    Args:
        file_path: 오디오 파일 경로
    
    Returns:
        AlbumArt 객체 또는 None
    """
    audio = AudioFile(file_path)
    return audio.get_album_art()


def set_album_art(audio_path: str, image_path: str) -> bool:
    """
    오디오 파일에 앨범 아트 설정 (편의 함수)
    
    이미지 파일을 읽어서 오디오 파일의 Front Cover로 설정합니다.
    
    Args:
        audio_path: 오디오 파일 경로
        image_path: 이미지 파일 경로
    
    Returns:
        성공 여부
    """
    audio = AudioFile(audio_path)
    if not audio.set_album_art_from_file(image_path):
        return False
    return audio.save()


def save_album_art(audio_path: str, output_path: str) -> bool:
    """
    오디오 파일에서 앨범 아트 추출하여 저장 (편의 함수)
    
    Args:
        audio_path: 오디오 파일 경로
        output_path: 저장할 이미지 파일 경로
    
    Returns:
        성공 여부
    """
    audio = AudioFile(audio_path)
    return audio.save_album_art_to_file(output_path)


def remove_album_art(audio_path: str) -> bool:
    """
    오디오 파일에서 앨범 아트 제거 (편의 함수)
    
    Args:
        audio_path: 오디오 파일 경로
    
    Returns:
        성공 여부
    """
    audio = AudioFile(audio_path)
    audio.remove_album_art()
    return audio.save()


def copy_album_art(source_path: str, target_path: str) -> bool:
    """
    한 오디오 파일에서 다른 오디오 파일로 앨범 아트 복사 (편의 함수)
    
    Args:
        source_path: 원본 오디오 파일 경로
        target_path: 대상 오디오 파일 경로
    
    Returns:
        성공 여부
    """
    source = AudioFile(source_path)
    album_art = source.get_album_art()
    
    if album_art is None:
        return False
    
    target = AudioFile(target_path)
    target.set_album_art(album_art.data, album_art.mime_type)
    return target.save()
