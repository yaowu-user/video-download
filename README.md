# 万能视频下载器（Video Downloader）

一个基于 **FastAPI + yt-dlp + React** 的自托管视频下载网站。粘贴链接即可解析视频信息，选择清晰度后下载，支持批量任务、MP3 音频提取，并针对抖音做了多层级解析兜底。

> 仅用于下载公开可访问、且你拥有下载权限的内容。请遵守目标平台的服务条款与当地版权法规。

## ✨ 功能特性

- **多平台解析**：基于 yt-dlp，支持 YouTube、Bilibili、抖音、TikTok、Twitter/X、Instagram 等 1000+ 站点。
- **极简流程**：粘贴 URL → 解析信息 → 选择清晰度 → 下载。
- **清晰度可选**：360P / 480P / 720P / 1080P / 最佳画质，以及仅提取 MP3 音频。
- **批量下载**：一次最多提交 10 个链接，独立任务、独立进度。
- **实时进度**：前端轮询任务状态，展示下载百分比与处理状态。
- **抖音专项支持**：yt-dlp 带 Cookie → 无 Cookie → Playwright → Selenium / undetected-chromedriver 逐级降级解析。
- **封面代理**：后端代理 B站 / YouTube 等带防盗链的封面图，避免前端 403。
- **友好错误提示**：无效链接、失效视频、需要 Cookie、缺少 FFmpeg 等情况给出中文提示。
- **无需数据库**：任务状态保存在内存中，开箱即用，适合个人部署。

## 🛠 技术栈

| 层级 | 技术 |
| --- | --- |
| 后端框架 | Python 3.10+ / FastAPI / Uvicorn |
| 下载核心 | yt-dlp（Python 库调用）、requests |
| 抖音兜底 | Playwright、Selenium、undetected-chromedriver（可选） |
| 任务调度 | `threading` + 线程安全的内存任务管理器 |
| 前端 | React 19 / Vite / TailwindCSS 3.4 / lucide-react |
| 媒体处理 | FFmpeg（音视频合并、MP3 提取） |

## 🏗 架构概览

```text
浏览器（React + Vite :5173）
        │  HTTP / JSON
        ▼
FastAPI（:8000）
  ├── API 层：解析 / 下载 / 状态 / 文件 / 批量
  ├── 业务层：YtDlpService（多层降级）+ TaskManager（内存任务）
  └── 存储层：backend/downloads/（临时文件，按需清理）
```

## 📁 项目结构

```text
video-downloader/
├── backend/
│   ├── main.py               # FastAPI 入口、路由与图片代理
│   ├── config.py             # 下载目录、清晰度映射、FFmpeg / Cookie 配置
│   ├── task_manager.py       # 线程安全的内存任务管理器
│   ├── ytdlp_service.py      # yt-dlp 封装、进度回调、多层 fallback
│   ├── douyin_resolver.py    # 抖音解析器统一入口（按可用性选择实现）
│   ├── douyin_final.py       # undetected-chromedriver 方案
│   ├── douyin_pw.py          # Playwright 方案
│   ├── douyin_selenium.py    # Selenium 方案
│   ├── requirements.txt
│   └── downloads/            # 下载文件（自动创建，不纳入版本管理）
├── frontend/
│   ├── src/
│   │   ├── App.jsx           # 页面组合与解析状态管理
│   │   ├── components/       # Hero / URLInput / VideoInfo / BatchDownload / Pricing / Footer
│   │   ├── api/client.js     # 后端 API 封装
│   │   └── index.css         # Tailwind 与自定义动画/样式
│   ├── public/
│   ├── index.html
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── postcss.config.js
│   └── package.json
├── dev/                      # 开发期探测 / 联调脚本（不参与线上运行）
├── start.bat                 # Windows 一键启动前后端
├── stop.bat                  # Windows 一键停止服务
├── .gitignore
└── README.md
```

## 🚀 快速开始

### 环境要求

- Python **3.10+**
- Node.js **18+**
- FFmpeg（推荐安装；缺失时可用 `imageio-ffmpeg` 兜底）

### 1. 安装后端依赖

```bash
cd backend
python -m pip install -r requirements.txt
```

如需抖音零 Cookie 兜底解析，再按需安装浏览器自动化依赖：

```bash
python -m pip install selenium webdriver-manager undetected-chromedriver playwright
python -m playwright install chromium
```

### 2. 启动后端（:8000）

```bash
cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

### 3. 安装并启动前端（:5173）

```bash
cd frontend
npm install
npm run dev
```

打开 <http://localhost:5173> 即可使用。

### Windows 一键启动

双击根目录的 [start.bat](start.bat) 会同时启动前后端；双击 [stop.bat](stop.bat) 停止 8000 / 5173 端口上的进程。

## ⚙️ 配置说明

### 后端环境变量

| 变量 | 说明 | 默认值 |
| --- | --- | --- |
| `FFMPEG_PATH` | 手动指定 FFmpeg 可执行文件路径 | 自动查找 PATH / imageio-ffmpeg |
| `COOKIE_BROWSER` | 从指定浏览器读取 Cookie，如 `chrome`、`edge`、`firefox` | 未启用 |
| `COOKIE_FILE` | Netscape 格式 Cookie 文件路径（优先级高于浏览器自动读取） | 未启用 |

示例（PowerShell）：

```powershell
$env:COOKIE_BROWSER = "chrome"
python -m uvicorn main:app --port 8000
```

### 前端环境变量

在 `frontend/` 下新建 `.env` 文件：

```env
VITE_API_BASE=http://localhost:8000
```

## 🔌 API 一览

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/` | 健康检查 |
| GET | `/api/qualities` | 可选清晰度列表 |
| POST | `/api/info` | 解析视频元信息（标题、封面、时长、格式） |
| POST | `/api/download` | 创建单个下载任务 |
| POST | `/api/batch-download` | 创建批量下载任务（最多 10 个） |
| GET | `/api/status/{task_id}` | 查询任务状态与进度 |
| GET | `/api/file/{task_id}` | 下载已完成的文件 |
| GET | `/api/tasks` | 列出全部任务 |
| DELETE | `/api/tasks/{task_id}` | 删除任务及其临时文件 |
| GET | `/api/proxy-image?url=` | 代理封面图，绕过防盗链 |
| GET | `/api/system-info` | FFmpeg 可用性等系统信息 |

请求示例：

```bash
curl -X POST http://localhost:8000/api/info \
  -H "Content-Type: application/json" \
  -d "{\"url\":\"https://www.bilibili.com/video/BV1GJ411x7h7\"}"
```

```bash
curl -X POST http://localhost:8000/api/download \
  -H "Content-Type: application/json" \
  -d "{\"url\":\"https://www.youtube.com/watch?v=xxxxxxxxxxx\",\"quality\":\"1080p\"}"
```

## 🎵 抖音解析策略

抖音反爬较严格，服务会按以下顺序自动尝试：

1. yt-dlp 携带浏览器 Cookie；
2. yt-dlp 不携带 Cookie；
3. Playwright 无头浏览器获取页面数据；
4. Selenium / undetected-chromedriver 兜底。

若仍失败，可导出 Netscape 格式 Cookie 并配置：

```powershell
$env:COOKIE_FILE = "cookies.txt"   # 文件放在 backend/ 下时可直接写文件名
```

## ❓ 常见问题

**Q：下载 1080P 时提示缺少 FFmpeg？**
A：高清晰度通常是音视频分离流，需要 FFmpeg 合并。安装 FFmpeg 并加入 PATH，或执行 `pip install imageio-ffmpeg`。

**Q：解析很慢或超时？**
A：YouTube / 抖音解析可能需要 10–30 秒，前端请求超时设置为 3 分钟。仍失败时检查网络与 Cookie 配置。

**Q：任务重启后消失了？**
A：当前使用内存任务管理，服务重启后任务清空；下载完成的文件仍保留在 `backend/downloads/`。

**Q：下载文件会一直保留吗？**
A：文件保存在 `backend/downloads/`，可通过 `DELETE /api/tasks/{task_id}` 删除；生产环境建议增加定时清理。

**Q：某些平台提示需要 Cookie？**
A：先在浏览器登录该平台，再通过 `COOKIE_BROWSER` 自动读取，或使用 `COOKIE_FILE` 指定导出的 Cookie 文件。

## 🧪 开发脚本

`dev/` 目录保留了开发阶段的探测与端到端联调脚本，例如：

- `probe_*.py`：平台页面结构 / 解析方案探测；
- `test_*.py`：本地 API 与下载流程验证。

这些脚本不参与线上运行，可按需删除或继续用于排查问题。

## 🗺 路线图

- [ ] 视频字幕总结与翻译（LLM）
- [ ] 会员 / 付费能力与 SQLite 持久化
- [ ] 定时清理过期下载文件
- [ ] Docker 部署与反向代理示例

## 📄 免责声明

本项目仅供学习与技术研究使用。请勿下载、传播未获授权的内容；因使用本项目产生的任何版权或合规问题由使用者自行承担。
