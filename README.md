[English](README.en.md) | **한국어**

# MP3Tag + Python 메타데이터 자동화 시스템

MP3Tag의 Tool 기능을 이용해 Python 스크립트를 호출하고, 선택된 여러 음악 파일의 태그(metadata)를 자동으로 정규화하고 업데이트하는 시스템입니다.

## 🎯 주요 기능

- **앨범 단위 캐싱**: 동일 앨범에 대해 ChatGPT API를 한 번만 호출하여 비용 절감
- **다중 파일 처리**: MP3Tag에서 여러 파일을 선택해도 하나의 Python 프로세스에서 처리
- **메타데이터 정규화**: ChatGPT API를 이용해 아티스트명, 앨범명, 날짜 등을 표준화
- **캐시 지속성**: 실행 간에도 캐시가 유지되어 재실행 시 API 호출 최소화

## 📚 문서

- [MP3Tag Tool 연동 가이드](Docs/MP3Tag-Tool-Integration.md) - MP3Tag 설정 및 변수 사용법
- [API Reference](Docs/API-Reference.md) - Python 모듈 API 문서

## 📁 파일 구조

```
Mp3Tag-Tools/
├── Docs/                          # 문서
│   ├── MP3Tag-Tool-Integration.md # MP3Tag 연동 가이드
│   └── API-Reference.md           # API 레퍼런스
├── album_cache.py      # 앨범별 정규화 결과 캐시 관리
├── chatgpt_client.py   # ChatGPT API 호출 및 앨범 단위 정규화
├── music_tool.py       # 메인 엔트리 포인트
├── queue_manager.py    # 파일 큐 및 마스터 프로세스 관리
├── tag_reader.py       # 음악 파일 태그 읽기
├── tag_writer.py       # 음악 파일 태그 쓰기
├── .env.example        # 환경변수 예시 파일
├── album_cache.json    # 캐시 저장 파일 (자동 생성)
├── queue.json          # 파일 목록 누적 (임시 파일)
└── queue.lock          # 마스터 프로세스 결정 (임시 파일)
```

## 🚀 설치 및 설정

### 1. 필수 라이브러리 설치

```bash
pip install -r requirements.txt
```

또는 개별 설치:
```bash
pip install mutagen openai python-dotenv
```

### 2. OpenAI API 키 설정

`.env` 파일을 생성하고 API 키를 설정하세요:

```bash
# .env.example 복사
copy .env.example .env

# .env 파일 편집하여 실제 API 키 입력
OPENAI_API_KEY=sk-your-actual-api-key-here
```

API 키는 https://platform.openai.com/api-keys 에서 발급받을 수 있습니다.

### 3. MP3Tag Tool 설정

MP3Tag에서 **Tools > Options > Tools** 메뉴로 이동하여:

- **Command**: 
  ```
  C:\Python39\python.exe
  ```
  (또는 사용 중인 Python 경로)

- **Parameters**: 
  ```
  "T:\@@ 음악 폴더 정리용 에셋\Mp3Tag-Tools\music_tool.py" "%_path%"
  ```

- **Working directory**: 
  ```
  T:\@@ 음악 폴더 정리용 에셋\Mp3Tag-Tools
  ```

## 🔄 동작 방식

1. **MP3Tag에서 여러 파일 선택** → 각 파일마다 Python 스크립트 실행
2. **각 Python 프로세스** → 자신의 파일 경로를 `queue.json`에 추가
3. **마스터 프로세스 결정** → `queue.lock` 파일 생성에 성공한 하나의 프로세스만 마스터
4. **마스터 프로세스** → 0.5초 대기 후 큐에 있는 모든 파일 처리
5. **앨범 단위 정규화**:
   - 캐시 확인 → 있으면 재사용
   - 없으면 ChatGPT API 호출 → 캐시 저장
6. **태그 업데이트** → 각 파일의 메타데이터 업데이트
7. **정리** → 큐 및 lock 파일 삭제

## 💡 캐싱 시스템

### 캐시 파일 위치
```
T:\@@ 음악 폴더 정리용 에셋\Mp3Tag-Tools\album_cache.json
```

### 캐시 구조 예시
```json
{
  "Prologue": {
    "album": "Prologue",
    "artist": "Hakui Koyori",
    "date": "2025"
  },
  "Blue Journey Vol.1": {
    "album": "Blue Journey Vol.1",
    "artist": "Various Artists",
    "date": "2024"
  }
}
```

### 캐시 수동 편집
`album_cache.json` 파일을 직접 편집하여 정규화 결과를 수동으로 설정할 수 있습니다.

## 📊 API 비용 최적화

| 최적화 | 설명 |
|--------|------|
| **앨범 단위 캐싱** | 동일 앨범 파일에서 API 호출 1번만 발생 |
| **캐시 파일 지속 저장** | 실행 종료 후에도 캐시 유지 |
| **마스터 프로세스 단일 호출** | 여러 파일 선택 시 API 호출을 하나로 통합 |
| **파일 개별 title 보존** | 파일별로 다른 정보는 캐시의 영향을 받지 않음 |

## 🔧 문제 해결

### 문제: "No module named 'mutagen'"
**해결**: `pip install mutagen` 실행

### 문제: "No module named 'openai'"
**해결**: `pip install openai` 실행

### 문제: API 호출 실패
**해결**: 
- OpenAI API 키가 올바르게 설정되었는지 확인
- 인터넷 연결 확인
- API 사용량 한도 확인

### 문제: 태그가 업데이트되지 않음
**해결**:
- 파일이 읽기 전용이 아닌지 확인
- 파일 경로에 특수문자가 없는지 확인
- MP3Tag에서 파일을 닫고 다시 열어보기

## 🎨 확장 가능한 기능

향후 추가 가능한 기능:

- 아티스트 단위 캐싱
- 트랙번호 기반 title 자동 정규화
- Hololive/Nijisanji 우선 규칙 추가
- 캐시 만료(expire) 기능
- local LLM fallback
- 앨범 표지 자동 다운로드
- 태그 변경 diff 출력
- batch log 기록

## 📝 라이선스

이 프로젝트는 개인 사용 목적으로 개발되었습니다.

