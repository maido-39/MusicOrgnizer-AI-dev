**English** | [한국어](README.md)

# MP3Tag + Python Metadata Automation System

A system that calls Python scripts using MP3Tag's Tool feature to automatically normalize and update metadata (tags) for multiple selected music files.

## 🎯 Key Features

- **Album-level Caching**: Reduces costs by calling ChatGPT API only once per album
- **Multi-file Processing**: Handles multiple files selected in MP3Tag within a single Python process
- **Metadata Normalization**: Standardizes artist names, album names, dates, etc. using ChatGPT API
- **Persistent Cache**: Cache persists between executions, minimizing API calls on re-runs

## 📚 Documentation

- [MP3Tag Tool Integration Guide](Docs/MP3Tag-Tool-Integration.md) - MP3Tag setup and variable usage
- [API Reference](Docs/API-Reference.md) - Python module API documentation

## 📁 File Structure

```
Mp3Tag-Tools/
├── Docs/                          # Documentation
│   ├── MP3Tag-Tool-Integration.md # MP3Tag integration guide
│   └── API-Reference.md           # API reference
├── album_cache.py      # Album normalization cache management
├── chatgpt_client.py   # ChatGPT API calls and album normalization
├── music_tool.py       # Main entry point
├── queue_manager.py    # File queue and master process management
├── tag_reader.py       # Music file tag reading
├── tag_writer.py       # Music file tag writing
├── .env.example        # Environment variable example file
├── album_cache.json    # Cache storage file (auto-generated)
├── queue.json          # File list accumulation (temp file)
└── queue.lock          # Master process determination (temp file)
```

## 🚀 Installation & Setup

### 1. Install Required Libraries

```bash
pip install -r requirements.txt
```

Or install individually:
```bash
pip install mutagen openai python-dotenv
```

### 2. Configure OpenAI API Key

Create a `.env` file and set your API key:

```bash
# Copy .env.example
copy .env.example .env

# Edit .env file with your actual API key
OPENAI_API_KEY=sk-your-actual-api-key-here
```

You can get an API key from https://platform.openai.com/api-keys

### 3. MP3Tag Tool Setup

In MP3Tag, navigate to **Tools > Options > Tools**:

- **Command**: 
  ```
  C:\Python39\python.exe
  ```
  (or your Python path)

- **Parameters**: 
  ```
  "T:\@@ 음악 폴더 정리용 에셋\Mp3Tag-Tools\music_tool.py" "%_path%"
  ```

- **Working directory**: 
  ```
  T:\@@ 음악 폴더 정리용 에셋\Mp3Tag-Tools
  ```

## 🔄 How It Works

1. **Select multiple files in MP3Tag** → Python script runs for each file
2. **Each Python process** → Adds its file path to `queue.json`
3. **Master process selection** → Only the process that successfully creates `queue.lock` becomes master
4. **Master process** → Waits 0.5 seconds, then processes all files in the queue
5. **Album-level normalization**:
   - Check cache → Reuse if exists
   - If not, call ChatGPT API → Save to cache
6. **Tag update** → Update metadata for each file
7. **Cleanup** → Delete queue and lock files

## 💡 Caching System

### Cache File Location
```
T:\@@ 음악 폴더 정리용 에셋\Mp3Tag-Tools\album_cache.json
```

### Cache Structure Example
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

### Manual Cache Editing
You can manually edit `album_cache.json` to set normalization results directly.

## 📊 API Cost Optimization

| Optimization | Description |
|--------------|-------------|
| **Album-level caching** | Only 1 API call per album |
| **Persistent cache file** | Cache persists after execution |
| **Single master process call** | API calls consolidated when selecting multiple files |
| **Per-file title preservation** | File-specific info not affected by cache |

## 🔧 Troubleshooting

### Problem: "No module named 'mutagen'"
**Solution**: Run `pip install mutagen`

### Problem: "No module named 'openai'"
**Solution**: Run `pip install openai`

### Problem: API call failure
**Solution**: 
- Verify OpenAI API key is correctly configured
- Check internet connection
- Check API usage limits

### Problem: Tags not updating
**Solution**:
- Ensure file is not read-only
- Check for special characters in file path
- Close and reopen the file in MP3Tag

## 🎨 Extensible Features

Possible future additions:

- Artist-level caching
- Track number-based title auto-normalization
- Hololive/Nijisanji priority rules
- Cache expiration feature
- Local LLM fallback
- Automatic album art download
- Tag change diff output
- Batch log recording

## 📝 License

This project was developed for personal use.
