# 项目技术报告：本地追番（搜索/下载/播放）

## 1. 项目背景与目标

本项目旨在提供一个“本地追番”工具链，把 **资源检索**、**种子下载（BT 客户端/优先 qBittorrent）** 与 **本地网页播放** 串联起来，形成一个在本机即可使用的闭环：

- 在网页中搜索动漫条目
- 查看对应条目的种子/磁力
- 一键下载种子到本地，并尝试通过 qBittorrent WebUI 自动开始下载
- 下载完成后，网页从本地目录读取视频列表并提供播放入口

项目强调：无账号体系、无远程存储、数据仅在本机，适合个人学习与本地媒体管理。

## 2. 技术栈

- 后端：Python + FastAPI
- 前端：静态页面（HTML/CSS/JS），通过 `fetch` 调用后端 API
- 资源抓取：requests + BeautifulSoup（bs4）+ lxml
- BT 下载联动：qBittorrent WebUI（HTTP API）

依赖声明见 `requirements.txt`。

## 3. 目录结构说明

- `app.py`
  - FastAPI 应用入口
  - 提供网页入口与 API
  - 对接 qBittorrent WebUI
  - 提供 `/media/{filename}` 的 Range 流式播放

- `mikanani_scraper.py`
  - `MikananiScraper`：负责
    - 搜索：`search_anime(keyword)`
    - 获取种子：`get_torrent_links(anime_url)`
    - 下载：`download_torrent(...)`（在 `app.py` 的 `/api/download` 中使用）

- `auto_downloader.py`
  - `AutoBTDownloader`：负责
    - 监控/处理 `downloads/` 中的新种子（脚本模式）
    - 查找 BT 客户端
    - 启动并探活 qBittorrent WebUI
    - 将 `.torrent` 交给 qBittorrent 开始下载（在 `app.py` 中也会被调用）

- `start_all.py`
  - 一键启动脚本
  - 同时启动：网页（uvicorn）、自动下载器、爬虫脚本
  - 会尝试自动打开浏览器

- `static/`
  - `index.html`：前端页面
  - `app.js`：前端交互逻辑（搜索/下载/播放/进度）
  - `styles.css`：样式

- 数据目录
  - `downloads/`：保存下载到本地的 `.torrent` 或磁力文本
  - `processing/`：自动下载器可能会移动已处理文件到此目录（用于去重/归档）
  - `completed/`：期望“下载完成的视频目录”，网页播放列表从这里读取

## 4. 系统架构与数据流

### 4.1 搜索与抓取

1. 前端输入关键词，调用后端：`GET /api/search?keyword=...`
2. 后端创建 `MikananiScraper` 并请求 搜索页面
3. 后端解析 HTML，返回结构化条目列表（标题、链接、集数/时间/字幕组等）

### 4.2 获取条目种子列表

1. 前端选择某条目，调用后端：`GET /api/links?url=...`
2. 后端抓取条目页面并解析可用的种子/磁力链接
3. 返回给前端展示

### 4.3 下载与联动启动 BT 下载

1. 前端点击“下载”，调用后端：`POST /api/download`（包含下载链接与可选文件名）
2. 后端下载内容到 `downloads/`
3. 若是 `.torrent`：后端尝试调用 `AutoBTDownloader.start_download(...)` 将任务提交至 qBittorrent
4. 前端收到结果：
   - `saved`：已保存文件路径
   - `started`：是否已成功提交到 BT 客户端
   - `detail`：失败原因（若有）

### 4.4 下载进度（qBittorrent WebUI）

1. 前端定时调用：`GET /api/qb/torrents`
2. 后端访问 `QB_WEBUI_URL` 的 `/api/v2/torrents/info` 并整形返回
3. 前端展示下载状态、速度、进度等

### 4.5 本地播放

1. 前端刷新“已下载视频”，调用：`GET /api/videos`
2. 后端扫描 `completed/`，返回视频文件列表
3. 前端选择文件播放：`<video src="/media/{filename}">`
4. 后端 `GET /media/{filename}` 支持 Range 请求，以支持拖动进度条

## 5. 接口清单（后端 FastAPI）

### 5.1 网页与静态资源

- `GET /`：返回 `static/index.html`
- `GET /static/*`：静态资源（JS/CSS）

### 5.2 爬虫相关

- `GET /api/search?keyword=...`
  - 入参：`keyword`（必填）
  - 出参：`{ "items": [...] }`

- `GET /api/links?url=...`
  - 入参：`url`（必填，条目链接）
  - 出参：`{ "items": [...] }`

- `POST /api/download`
  - 入参：JSON：`{ "url": "...", "name": "可选" }`
  - 出参：`{ "saved": "...", "started": true/false, "detail": "..." }`

### 5.3 本地媒体

- `GET /api/videos`
  - 出参：`{ "items": [{"name":...,"size":...,"url":...}] }`

- `GET /media/{filename}`
  - 支持：Range 请求
  - 用途：网页端 `<video>` 播放

### 5.4 qBittorrent 控制

- `GET /api/qb/torrents`
  - 用途：查看任务列表与进度

- `POST /api/qb/pause`
  - 入参：`{ "hashes": ["..."] }` 或 `{"hashes":"hash1|hash2"}`

- `POST /api/qb/resume`
  - 同上

- `POST /api/qb/delete`
  - 入参：`{ "hashes": "...", "deleteFiles": true/false }`

## 6. 运行方式与配置

### 6.1 安装依赖

```bash
pip install -r requirements.txt
```

### 6.2 启动网页

```bash
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

浏览器访问：

```text
http://127.0.0.1:8000
```

### 6.3 一键启动

```bash
python start_all.py
```

默认会在 `8001` 启动网页并尝试自动打开浏览器。

### 6.4 qBittorrent WebUI 环境变量

- `QB_WEBUI_URL`（默认 `http://127.0.0.1:9090`）
- `QB_USERNAME`（默认 `admin`）
- `QB_PASSWORD`（默认 `adminadmin`）

Windows PowerShell 示例：

```powershell
$env:QB_WEBUI_URL = "http://127.0.0.1:9090"
$env:QB_USERNAME = "admin"
$env:QB_PASSWORD = "adminadmin"
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

### 6.5 目录约定（重要）

- 网页播放列表来自：`completed/`
- 建议将 BT 客户端（尤其 qBittorrent）的“默认保存路径/下载完成路径”设置为本项目的 `completed/` 目录

否则：即使下载完成，网页也可能看不到视频文件。

## 7. 已知限制与注意事项

- 浏览器通常不原生支持播放 `.mkv`：
  - 后端已支持 Range，但浏览器解码能力仍可能不足
  - 推荐 `.mp4/.webm`，或下载后用本地播放器播放

- 对外部站点依赖：
  - Mikanani 页面结构变动会导致解析失败（已做多选择器尝试，但仍可能需要维护）

- qBittorrent 可用性：
  - 若 WebUI 未启动或账号密码不匹配，`/api/qb/*` 会不可用
  - 下载联动可能会失败，前端会得到 `started=false` 与 `detail`

## 8. 后续可改进方向（建议）

- 增加 `.env` 或配置文件（统一端口、目录、qB 账号）
- `app.py` 中对下载联动失败的错误提示更精细（区分网络、认证、端口不可达等）
- 增加日志与可观测性：
  - 为爬虫解析失败、qB 调用失败、文件扫描等添加统一日志格式
- 前端增强：
  - 下载进度列表支持排序/过滤
  - 播放列表支持封面/分组

---

效果如图：![image-20260224224307843](C:\Users\24501\AppData\Roaming\Typora\typora-user-images\image-20260224224307843.png)

![屏幕截图 2026-02-24 224105](C:\Users\24501\Pictures\Screenshots\屏幕截图 2026-02-24 224105.png)
