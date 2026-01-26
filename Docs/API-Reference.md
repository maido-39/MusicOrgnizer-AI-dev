# API Reference

이 프로젝트에서 제공하는 Python 모듈 API 문서입니다.

---

## chatgpt_client.py

OpenAI ChatGPT API를 호출하는 클라이언트 모듈입니다.

### `chat_completion()`

일반 텍스트 응답을 받는 함수입니다.

```python
def chat_completion(
    user_prompt: str,
    system_prompt: Optional[str] = None,
    model: str = "gpt-4o-mini",
    temperature: float = 0.3,
    json_mode: bool = False,
    max_retries: int = 3,
    retry_delay: float = 1.0,
) -> Optional[str]
```

**Parameters:**
| 파라미터 | 타입 | 기본값 | 설명 |
|----------|------|--------|------|
| `user_prompt` | `str` | (필수) | 사용자 프롬프트 |
| `system_prompt` | `str \| None` | `None` | 시스템 프롬프트 |
| `model` | `str` | `"gpt-4o-mini"` | 사용할 모델 |
| `temperature` | `float` | `0.3` | 응답의 창의성 (0.0~2.0) |
| `json_mode` | `bool` | `False` | JSON 응답 모드 |
| `max_retries` | `int` | `3` | 최대 재시도 횟수 |
| `retry_delay` | `float` | `1.0` | 재시도 간 대기 시간 (초) |

**Returns:** `str | None` - API 응답 텍스트, 실패 시 `None`

**Example:**
```python
from chatgpt_client import chat_completion

response = chat_completion(
    user_prompt="한국의 수도는?",
    system_prompt="너는 지리 전문가야.",
    temperature=0.5
)
print(response)  # "서울입니다."
```

---

### `chat_completion_json()`

JSON 응답을 받아 파싱된 dict를 반환하는 함수입니다.

```python
def chat_completion_json(
    user_prompt: str,
    system_prompt: Optional[str] = None,
    model: str = "gpt-4o-mini",
    temperature: float = 0.3,
    max_retries: int = 3,
) -> Optional[dict]
```

**Parameters:**
| 파라미터 | 타입 | 기본값 | 설명 |
|----------|------|--------|------|
| `user_prompt` | `str` | (필수) | 사용자 프롬프트 |
| `system_prompt` | `str \| None` | `None` | 시스템 프롬프트 (JSON 출력 지시 권장) |
| `model` | `str` | `"gpt-4o-mini"` | 사용할 모델 |
| `temperature` | `float` | `0.3` | 응답의 창의성 |
| `max_retries` | `int` | `3` | 최대 재시도 횟수 |

**Returns:** `dict | None` - 파싱된 JSON, 실패 시 `None`

**Example:**
```python
from chatgpt_client import chat_completion_json

result = chat_completion_json(
    user_prompt="아이폰 15의 정보를 JSON으로 알려줘",
    system_prompt="응답은 반드시 JSON 형식으로 해줘. {name, price, release_date}",
    temperature=0.2
)
print(result)
# {"name": "iPhone 15", "price": "1,250,000원", "release_date": "2023-09-22"}
```

---

### `normalize_album()`

앨범 메타데이터를 정규화하는 함수입니다. 캐시를 사용합니다.

```python
def normalize_album(raw_tags: dict) -> dict
```

**Parameters:**
| 파라미터 | 타입 | 설명 |
|----------|------|------|
| `raw_tags` | `dict` | 원본 태그 (`album`, `artist`, `date` 등) |

**Returns:** `dict` - 정규화된 태그

**Example:**
```python
from chatgpt_client import normalize_album

raw = {"album": " prologue ", "artist": "hakui koyori", "date": "2025-01-15"}
normalized = normalize_album(raw)
print(normalized)
# {"album": "Prologue", "artist": "Hakui Koyori", "date": "2025"}
```

---

## audio_file.py

음악 파일의 메타데이터를 읽고 쓰는 모듈입니다.

### `AudioFile` 클래스

```python
class AudioFile:
    def __init__(self, file_path: str)
```

**Properties:**
| 속성 | 타입 | 설명 |
|------|------|------|
| `file_info` | `FileInfo` | 파일 정보 |
| `audio_info` | `AudioInfo` | 오디오 정보 |
| `format` | `AudioFormat` | 파일 포맷 |
| `is_valid` | `bool` | 유효한 파일인지 |
| `error` | `str \| None` | 에러 메시지 |
| `title` | `str` | 제목 |
| `artist` | `str` | 아티스트 |
| `album` | `str` | 앨범 |
| `albumartist` | `str` | 앨범 아티스트 |
| `date` | `str` | 날짜/연도 |
| `genre` | `str` | 장르 |
| `tracknumber` | `str` | 트랙 번호 |
| `discnumber` | `str` | 디스크 번호 |
| `composer` | `str` | 작곡가 |
| `bpm` | `str` | BPM |
| `comment` | `str` | 코멘트 |

**Methods:**

```python
def get_album_art(self) -> Optional[AlbumArt]
def set_album_art(self, image_data: bytes, mime_type: str = "image/jpeg") -> bool
def get_all_tags(self) -> dict
def save(self) -> bool
```

**Example:**
```python
from audio_file import AudioFile

audio = AudioFile("song.mp3")
print(f"제목: {audio.title}")
print(f"아티스트: {audio.artist}")

# 태그 수정
audio.title = "New Title"
audio.artist = "New Artist"
audio.save()
```

---

## album_cache.py

앨범 단위 캐시를 관리하는 모듈입니다.

### `get_cached_album()`

```python
def get_cached_album(album_name: str) -> Optional[dict]
```

캐시에서 앨범 정보를 가져옵니다.

### `set_cached_album()`

```python
def set_cached_album(album_name: str, data: dict) -> None
```

앨범 정보를 캐시에 저장합니다.

---

## 사용 예시

### 전체 워크플로우

```python
from audio_file import AudioFile
from chatgpt_client import normalize_album

# 1. 파일 열기
audio = AudioFile("D:/Music/song.mp3")

# 2. 현재 태그 읽기
raw_tags = {
    "album": audio.album,
    "artist": audio.artist,
    "date": audio.date
}

# 3. 정규화 (캐시 + API)
normalized = normalize_album(raw_tags)

# 4. 태그 업데이트
audio.album = normalized.get("album", audio.album)
audio.artist = normalized.get("artist", audio.artist)
audio.date = normalized.get("date", audio.date)

# 5. 저장
audio.save()
```
