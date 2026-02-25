# AGENTS.md - Agent Coding Guidelines

This project is a Python-based anime BT torrent scraper with a FastAPI web interface.

## Project Structure

```
.
├── app.py                 # FastAPI backend (port 8000)
├── mikanani_scraper.py    # Core scraper module
├── auto_downloader.py     # BT torrent auto-downloader
├── start_all.py          # One-click startup script
├── requirements.txt      # Python dependencies
├── static/               # Frontend assets (HTML/CSS/JS)
├── downloads/            # Downloaded torrent files
├── completed/            # Completed downloads
└── .venv/                # Virtual environment
```

## Build/Lint/Test Commands

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Run the Web Application
```bash
# Using start_all.py (recommended)
python start_all.py

# Or directly with uvicorn
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

### Run Individual Components
```bash
# CLI scraper
python mikanani_scraper.py

# Auto downloader
python auto_downloader.py

# Web only
python start_all.py
# Select option 3
```

### Run Single Test
This project does not have a formal test framework. Manual testing via:
- CLI: `python mikanani_scraper.py` then search for anime
- Web: Visit http://127.0.0.1:8000

### Linting
No formal linter configured. Code should follow PEP 8 guidelines.

## Code Style Guidelines

### Imports
- Standard library first, then third-party, then local
- Use absolute imports from package root
- Example:
  ```python
  from __future__ import annotations
  
  import os
  import time
  from typing import Any, Optional
  
  import requests
  from fastapi import FastAPI
  
  from mikanani_scraper import MikananiScraper
  ```

### Formatting
- 4 spaces for indentation
- Maximum line length: 120 characters
- Use blank lines sparingly to separate logical sections
- No trailing whitespace

### Types
- Use type hints for function parameters and return values
- Use `Any` for flexible types
- Example:
  ```python
  def api_search(keyword: str) -> JSONResponse:
      ...
  
  def _qb_get_session() -> Any:
      ...
  ```

### Naming Conventions
- `snake_case` for functions, methods, and variables
- `PascalCase` for classes
- `UPPER_SNAKE_CASE` for constants
- Descriptive names preferred over abbreviations

### Error Handling
- Use try/except blocks for external operations (HTTP requests, file I/O)
- Raise `HTTPException` for API errors with appropriate status codes
- Catch specific exceptions, not bare `Exception`
- Log errors appropriately using print() (current convention)

### FastAPI Specific
- Use appropriate response types (`JSONResponse`, `HTMLResponse`, `FileResponse`)
- Validate request parameters with FastAPI's built-in validation
- Return structured JSON responses

### File Paths
- Use `pathlib.Path` for file operations (preferred in new code)
- Use `os.path` for legacy code consistency
- Always use `resolve()` for path security checks

### Security
- Never hardcode credentials - use environment variables
- Validate and sanitize user inputs
- Use path traversal protection for file access endpoints

## Environment Variables

Required configuration (set before running):
- `MIKANANI_BASE_URL`: Target site base URL (required)
- `QB_WEBUI_URL`: qBittorrent WebUI URL (default: http://127.0.0.1:9090)
- `QB_USERNAME`: qBittorrent username (default: admin)
- `QB_PASSWORD`: qBittorrent password (default: adminadmin)

## Key Patterns

### HTTP Session Management
```python
def _qb_get_session() -> Any:
    import requests
    s = requests.Session()
    # ... login logic
    return s
```

### Path Safety Check
```python
def _safe_join_media(filename: str) -> Path:
    filename = filename.replace("\\", "/")
    if "/" in filename or filename.startswith("."):
        raise HTTPException(status_code=400, detail="invalid filename")
    p = (COMPLETED_DIR / filename).resolve()
    if COMPLETED_DIR.resolve() not in p.parents:
        raise HTTPException(status_code=400, detail="invalid path")
    return p
```

### Streaming Response
```python
def iterfile() -> Any:
    with open(path, "rb") as f:
        f.seek(start)
        remaining = end - start + 1
        chunk_size = 1024 * 1024
        while remaining > 0:
            chunk = f.read(min(chunk_size, remaining))
            if not chunk:
                break
            remaining -= len(chunk)
            yield chunk
```
