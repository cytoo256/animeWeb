from __future__ import annotations

import mimetypes
import os
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

from mikanani_scraper import MikananiScraper


BASE_DIR = Path(__file__).parent
DOWNLOADS_DIR = BASE_DIR / "downloads"
COMPLETED_DIR = BASE_DIR / "completed"

DOWNLOADS_DIR.mkdir(exist_ok=True)
COMPLETED_DIR.mkdir(exist_ok=True)

app = FastAPI()

static_dir = BASE_DIR / "static"
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


QB_WEBUI_URL = os.environ.get("QB_WEBUI_URL", "http://127.0.0.1:9090").rstrip("/")
QB_USERNAME = os.environ.get("QB_USERNAME", "admin")
QB_PASSWORD = os.environ.get("QB_PASSWORD", "adminadmin")


def _qb_get_session() -> Any:
    import requests

    s = requests.Session()

    try:
        r = s.get(f"{QB_WEBUI_URL}/api/v2/app/version", timeout=2)
        if r.status_code == 200:
            return s
    except Exception:
        pass

    try:
        r = s.post(
            f"{QB_WEBUI_URL}/api/v2/auth/login",
            data={"username": QB_USERNAME, "password": QB_PASSWORD},
            timeout=3,
        )
        if r.status_code == 200:
            return s
    except Exception:
        pass

    return None


def _qb_require_session() -> Any:
    s = _qb_get_session()
    if not s:
        raise HTTPException(status_code=503, detail="qBittorrent WebUI unavailable")
    return s


@app.get("/")
def index() -> HTMLResponse:
    index_path = static_dir / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=500, detail="static/index.html not found")
    return HTMLResponse(index_path.read_text(encoding="utf-8"))


@app.get("/api/search")
def api_search(keyword: str) -> JSONResponse:
    keyword = (keyword or "").strip()
    if not keyword:
        raise HTTPException(status_code=400, detail="keyword is required")
    scraper = MikananiScraper()
    results = scraper.search_anime(keyword)
    return JSONResponse({"items": results})


@app.get("/api/links")
def api_links(url: str) -> JSONResponse:
    url = (url or "").strip()
    if not url:
        raise HTTPException(status_code=400, detail="url is required")
    scraper = MikananiScraper()
    links = scraper.get_torrent_links(url)
    return JSONResponse({"items": links})


@app.post("/api/download")
async def api_download(payload: dict[str, Any]) -> JSONResponse:
    url = str(payload.get("url", "")).strip()
    name = str(payload.get("name", "")).strip() or None
    if not url:
        raise HTTPException(status_code=400, detail="url is required")

    scraper = MikananiScraper()
    saved = scraper.download_torrent(url, str(DOWNLOADS_DIR), filename=name)
    if not saved:
        raise HTTPException(status_code=500, detail="download failed")

    saved_path = Path(saved)

    started = False
    start_detail: Optional[str] = None
    if saved_path.suffix.lower() == ".torrent":
        try:
            from auto_downloader import AutoBTDownloader

            downloader = AutoBTDownloader(DOWNLOADS_DIR, COMPLETED_DIR)
            started = downloader.start_download(saved_path)
        except Exception as e:
            started = False
            start_detail = str(e)

    return JSONResponse(
        {
            "saved": str(saved_path),
            "started": started,
            "detail": start_detail,
        }
    )


@app.get("/api/videos")
def api_videos() -> JSONResponse:
    """获取已下载的视频列表"""
    items: list[dict[str, Any]] = []
    exts = {".mp4", ".webm", ".mkv", ".avi", ".mov"}

    for p in sorted(COMPLETED_DIR.glob("*")):
        if not p.is_file():
            continue
        if p.suffix.lower() not in exts:
            continue
        items.append(
            {
                "name": p.name,
                "size": p.stat().st_size,
                "url": f"/media/{p.name}",
            }
        )

    return JSONResponse({"items": items})


@app.get("/api/qb/torrents")
def api_qb_torrents() -> JSONResponse:
    s = _qb_require_session()
    try:
        r = s.get(f"{QB_WEBUI_URL}/api/v2/torrents/info", timeout=5)
        if r.status_code != 200:
            raise HTTPException(status_code=502, detail=f"qBittorrent error: {r.text}")

        items = r.json()
        shaped: list[dict[str, Any]] = []
        for t in items:
            shaped.append(
                {
                    "hash": t.get("hash"),
                    "name": t.get("name"),
                    "progress": t.get("progress"),
                    "state": t.get("state"),
                    "size": t.get("size"),
                    "completed": t.get("completed"),
                    "dlspeed": t.get("dlspeed"),
                    "upspeed": t.get("upspeed"),
                    "eta": t.get("eta"),
                    "num_seeds": t.get("num_seeds"),
                    "num_leechs": t.get("num_leechs"),
                    "save_path": t.get("save_path"),
                }
            )

        return JSONResponse({"items": shaped})
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def _qb_hashes(payload: dict[str, Any]) -> str:
    hashes = payload.get("hashes")
    if isinstance(hashes, list):
        hashes = "|".join([str(x) for x in hashes if str(x).strip()])
    hashes = str(hashes or "").strip()
    if not hashes:
        raise HTTPException(status_code=400, detail="hashes is required")
    return hashes


@app.post("/api/qb/pause")
async def api_qb_pause(payload: dict[str, Any]) -> JSONResponse:
    s = _qb_require_session()
    hashes = _qb_hashes(payload)
    r = s.post(f"{QB_WEBUI_URL}/api/v2/torrents/pause", data={"hashes": hashes}, timeout=5)
    if r.status_code != 200:
        raise HTTPException(status_code=502, detail=f"qBittorrent error: {r.text}")
    return JSONResponse({"ok": True})


@app.post("/api/qb/resume")
async def api_qb_resume(payload: dict[str, Any]) -> JSONResponse:
    s = _qb_require_session()
    hashes = _qb_hashes(payload)
    r = s.post(f"{QB_WEBUI_URL}/api/v2/torrents/resume", data={"hashes": hashes}, timeout=5)
    if r.status_code != 200:
        raise HTTPException(status_code=502, detail=f"qBittorrent error: {r.text}")
    return JSONResponse({"ok": True})


@app.post("/api/qb/delete")
async def api_qb_delete(payload: dict[str, Any]) -> JSONResponse:
    s = _qb_require_session()
    hashes = _qb_hashes(payload)
    delete_files = bool(payload.get("deleteFiles", False))
    r = s.post(
        f"{QB_WEBUI_URL}/api/v2/torrents/delete",
        data={"hashes": hashes, "deleteFiles": "true" if delete_files else "false"},
        timeout=10,
    )
    if r.status_code != 200:
        raise HTTPException(status_code=502, detail=f"qBittorrent error: {r.text}")
    return JSONResponse({"ok": True})


def _safe_join_media(filename: str) -> Path:
    filename = filename.replace("\\", "/")
    if "/" in filename or filename.startswith("."):
        raise HTTPException(status_code=400, detail="invalid filename")

    p = (COMPLETED_DIR / filename).resolve()
    if COMPLETED_DIR.resolve() not in p.parents and p != COMPLETED_DIR.resolve():
        raise HTTPException(status_code=400, detail="invalid path")
    if not p.exists() or not p.is_file():
        raise HTTPException(status_code=404, detail="file not found")
    return p


@app.get("/media/{filename}")
def media(filename: str, request: Request) -> Response:
    path = _safe_join_media(filename)
    file_size = path.stat().st_size

    range_header = request.headers.get("range")
    content_type, _ = mimetypes.guess_type(str(path))
    content_type = content_type or "application/octet-stream"

    if not range_header:
        return FileResponse(str(path), media_type=content_type)

    try:
        units, rng = range_header.split("=", 1)
        if units.strip().lower() != "bytes":
            raise ValueError
        start_s, end_s = rng.split("-", 1)
        start = int(start_s) if start_s else 0
        end = int(end_s) if end_s else file_size - 1
        if start < 0 or end < start:
            raise ValueError
        end = min(end, file_size - 1)
    except ValueError:
        raise HTTPException(status_code=416, detail="invalid range")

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

    headers = {
        "Content-Range": f"bytes {start}-{end}/{file_size}",
        "Accept-Ranges": "bytes",
        "Content-Length": str(end - start + 1),
    }

    return StreamingResponse(iterfile(), status_code=206, media_type=content_type, headers=headers)
