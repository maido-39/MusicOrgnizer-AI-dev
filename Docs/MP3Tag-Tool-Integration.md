# MP3Tag Tool 연동 가이드

MP3Tag의 Tool 기능을 이용해 외부 스크립트(Python 등)를 호출하는 방법을 설명합니다.

## Tool 설정 방법

### 1. Tool 메뉴 접근

1. MP3Tag 실행
2. **Tools** → **Options** 클릭 (또는 `Ctrl+O`)
3. 왼쪽 메뉴에서 **Tools** 선택

### 2. 새 Tool 추가

| 항목 | 설명 | 예시 |
|------|------|------|
| **Name** | Tool 이름 (메뉴에 표시됨) | `Python Metadata Tool` |
| **Path** | 실행할 프로그램 경로 | `C:\Python39\python.exe` |
| **Parameter** | 프로그램에 전달할 인자 | `"script.py" "%_path%"` |
| **Working directory** | 작업 디렉토리 | `T:\Mp3Tag-Tools` |

### 3. 옵션 설정

| 옵션 | 설명 |
|------|------|
| **for all selected files** | 선택된 각 파일마다 Tool 실행 |
| **for each selected file** | 선택된 모든 파일에 대해 한 번만 실행 |
| **Wait for program to finish** | 프로그램이 종료될 때까지 대기 |

---

## MP3Tag 변수 (Placeholders)

Tool의 Parameter에서 사용할 수 있는 변수들입니다.

### 파일 정보

| 변수 | 설명 | 예시 |
|------|------|------|
| `%_path%` | 파일 전체 경로 | `D:\Music\song.mp3` |
| `%_filename%` | 파일명 (확장자 포함) | `song.mp3` |
| `%_filename_ext%` | 파일명 (확장자 포함) | `song.mp3` |
| `%_directory%` | 파일이 있는 폴더 경로 | `D:\Music` |
| `%_parent_directory%` | 상위 폴더명 | `Music` |
| `%_folderpath%` | 폴더 전체 경로 | `D:\Music\` |
| `%_extension%` | 확장자 | `mp3` |

### 태그 정보

| 변수 | 설명 |
|------|------|
| `%artist%` | 아티스트 |
| `%album%` | 앨범명 |
| `%title%` | 곡 제목 |
| `%track%` | 트랙 번호 |
| `%year%` | 연도 |
| `%genre%` | 장르 |
| `%comment%` | 코멘트 |
| `%albumartist%` | 앨범 아티스트 |
| `%composer%` | 작곡가 |
| `%discnumber%` | 디스크 번호 |
| `%bpm%` | BPM |

### 오디오 정보

| 변수 | 설명 |
|------|------|
| `%_bitrate%` | 비트레이트 (kbps) |
| `%_samplerate%` | 샘플레이트 (Hz) |
| `%_channels%` | 채널 수 |
| `%_length%` | 재생 시간 (mm:ss) |
| `%_length_seconds%` | 재생 시간 (초) |
| `%_codec%` | 코덱 |
| `%_mode%` | 모드 (VBR/CBR 등) |

### 커스텀 태그

| 변수 | 설명 |
|------|------|
| `%FIELD_NAME%` | 커스텀 필드 (대문자) |
| `$meta(FIELD_NAME)` | 커스텀 필드 함수 |

---

## Parameter 예시

### 기본 사용

```
"C:\scripts\my_tool.py" "%_path%"
```

### 여러 변수 전달

```
"C:\scripts\my_tool.py" "%_path%" "%artist%" "%album%"
```

### 따옴표 처리

공백이 포함된 경로를 위해 항상 `"` 따옴표로 감싸는 것을 권장합니다:

```
"C:\My Scripts\tool.py" "%_path%"
```

### 조건부 파라미터

```
"tool.py" "%_path%" $if(%album%,%album%,Unknown)
```

---

## Python 스크립트에서 받기

### sys.argv로 받기

```python
import sys

if len(sys.argv) < 2:
    print("파일 경로가 필요합니다")
    sys.exit(1)

file_path = sys.argv[1]
print(f"파일: {file_path}")
```

### 여러 인자 받기

```python
import sys

file_path = sys.argv[1]
artist = sys.argv[2] if len(sys.argv) > 2 else ""
album = sys.argv[3] if len(sys.argv) > 3 else ""
```

---

## 다중 파일 처리

MP3Tag에서 여러 파일을 선택하고 Tool을 실행하면, **각 파일마다 별도의 프로세스**가 실행됩니다.

### 문제점

- 10개 파일 선택 → 10개 Python 프로세스 동시 실행
- API 호출이 중복됨
- 리소스 낭비

### 해결책: Queue 기반 처리

이 프로젝트의 `music_tool.py`는 다음과 같이 처리합니다:

1. 각 프로세스가 파일 경로를 공유 큐에 추가
2. Lock 파일을 이용해 마스터 프로세스 결정
3. 마스터만 실제 처리 수행
4. 나머지 프로세스는 조용히 종료

---

## 참고 링크

- [MP3Tag 공식 문서](https://docs.mp3tag.de/)
- [MP3Tag Scripting Functions](https://docs.mp3tag.de/scripting/)
- [MP3Tag Community Forums](https://community.mp3tag.de/)
