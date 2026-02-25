#  Scraper

A Python-based anime BT torrent scraper with FastAPI web interface.

## Features

- Web UI for searching anime torrents (BiliBili-style layout)
- CLI mode for terminal usage
- Auto-downloader monitors folder and starts downloads automatically
- Integration with qBittorrent WebUI for automatic downloads
- Support for torrent files and magnet links

## Installation

```bash
# Clone the repository
git clone <your-repo-url>
cd <repo-name>

# Install dependencies
pip install -r requirements.txt
```

## Configuration

Set environment variables before running:

- `MIKANANI_BASE_URL`: Target site base URL (required)

Optional qBittorrent configuration:

- `QB_WEBUI_URL`: qBittorrent WebUI URL (default: http://127.0.0.1:9090)
- `QB_USERNAME`: qBittorrent username (default: admin)
- `QB_PASSWORD`: qBittorrent password (default: adminadmin)

## Usage

### Option 1: One-Click Startup (Recommended)

```bash
python start_all.py
```

Select an option:

- **3**: Web only
- **4**: Web + Auto downloader
- **5**: CLI + Auto downloader + Web

### Option 2: Web Only

```bash
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Then open http://127.0.0.1:8000 in your browser.

### Option 3: CLI Mode

```bash
python mikanani_scraper.py
```

### Option 4: Auto Downloader Only

```bash
python auto_downloader.py
```

## Web UI Features

- **Search**: Enter keywords and click search
- **Get Torrents**: Click "View Torrents" on search results
- **Download**: Click "Download" to save torrent to `downloads/` and auto-start download via qBittorrent
- **Play**: Downloaded videos from `completed/` can be played directly

Note: Browsers may not support direct playback of MKV files. Use MP4/WebM or a local player.

## Auto Downloader

The auto downloader monitors the `downloads/` folder and automatically:

- Loads torrent files into qBittorrent
- Opens magnet links
- Moves processed files to `processing/` folder

## Project Structure

```
.
├── app.py                 # FastAPI backend
├── mikanani_scraper.py    # Core scraper module
├── auto_downloader.py     # BT torrent auto-downloader
├── start_all.py           # One-click startup script
├── requirements.txt       # Python dependencies
├── static/                # Frontend assets
├── downloads/             # Downloaded torrent files
├── completed/             # Completed downloads
└── processing/            # Processed files
```

## API Endpoints

| Endpoint               | Method | Description       |
| ---------------------- | ------ | ----------------- |
| `/`                    | GET    | Web UI            |
| `/api/search`          | GET    | Search anime      |
| `/api/links`           | GET    | Get torrent links |
| `/api/download`        | POST   | Download torrent  |
| `/api/torrents`        | GET    | List downloads    |
| `/api/torrents/{hash}` | DELETE | Delete torrent    |

## License

MIT
