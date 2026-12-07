"""FastAPI 入口 - 视频下载 API"""
import os
import io
import requests
from pathlib import Path
from typing import List, Optional
from urllib.parse import unquote, urlparse

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from config import DOWNLOAD_DIR, MAX_CONCURRENT_DOWNLOADS
from task_manager import task_manager, TaskStatus
from ytdlp_service import yt_dlp_service


# ========== FastAPI 应用 ==========
app = FastAPI(
    title="万能视频下载 API",
    description="基于 yt-dlp 的多平台视频下载服务",
    version="1.1.0",
)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ========== 请求/响应模型 ==========

class VideoInfoRequest(BaseModel):
    url: str = Field(..., description="视频URL")


class DownloadRequest(BaseModel):
    url: str = Field(..., description="视频URL")
    quality: str = Field("best", description="清晰度: 360p/480p/720p/1080p/best/mp3")


class BatchDownloadRequest(BaseModel):
    urls: List[str] = Field(..., min_length=1, max_length=10)
    quality: str = Field("best")


# ========== 安全白名单（图片代理允许的域名）==========
ALLOWED_IMAGE_HOSTS = [
    'i0.hdslb.com', 'i1.hdslb.com', 'i2.hdslb.com', 'i3.hdslb.com',
    'i4.hdslb.com', 'i5.hdslb.com', 'i6.hdslb.com',  # B站封面
    'pic.bilibili.com',
    'i.ytimg.com', 'yt3.ggpht.com', 'googleusercontent.com',  # YouTube
    'p16-sign.tiktokcdn.com', 'p77-sign.tiktokcdn.com',  # TikTok
    'picsum.photos', 'imgur.com', 'i.imgur.com',
    's3.amazonaws.com', 'cloudflare.com', 'cf.shopee.sg',
    'static.wikia.nocookie.net',
    'vodkgeyttp8.music.126.net',  # 网易云
]


# ========== API 端点 ==========

@app.get("/")
async def root():
    """根路径 - 健康检查"""
    return {
        "status": "ok",
        "service": "万能视频下载 API",
        "version": "1.1.0",
    }


@app.get("/api/proxy-image")
async def proxy_image(url: str = Query(..., description="要代理的图片URL")):
    """
    图片代理 - 解决B站/YouTube封面防盗链问题
    后端带上正确的 User-Agent 和 Referer 请求图片，返回给前端
    """
    try:
        decoded_url = unquote(url)
        parsed = urlparse(decoded_url)
        hostname = parsed.hostname or ""

        # 安全检查：域名白名单
        allowed = any(hostname.endswith(allowed) or hostname == allowed
                      for allowed in ALLOWED_IMAGE_HOSTS)
        if not allowed:
            # 放行常见 CDN
            if not any(kw in hostname for kw in ['cdn', 'static', 'img', 'image', 'photo', 'media']):
                raise HTTPException(status_code=403, detail=f"不允许代理该域名: {hostname}")

        # 构造 referer（尝试从 URL hostname 推断平台）
        referer = ""
        h = hostname
        # B站所有 CDN 都用 bilibili referer
        if any(x in h for x in ['hdslb.com', 'bilibili.com', 'bcdn.net', 'akamaized.net']):
            referer = "https://www.bilibili.com/"
        elif any(x in h for x in ['youtube.com', 'ytimg.com', 'ggpht.com', 'googleusercontent.com']):
            referer = "https://www.youtube.com/"
        elif any(x in h for x in ['tiktokcdn.com', 'douyinpic.com']):
            referer = "https://www.douyin.com/"

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": referer,
            "Accept": "image/webp,image/apng,image/*,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        }

        resp = requests.get(decoded_url, headers=headers, timeout=10, stream=True)
        resp.raise_for_status()

        # 构建流式响应
        media_type = resp.headers.get('Content-Type', 'image/jpeg')
        content = resp.content
        return StreamingResponse(
            io.BytesIO(content),
            media_type=media_type,
            headers={
                "Cache-Control": "public, max-age=86400",
                "Content-Length": str(len(content)),
            }
        )
    except requests.exceptions.Timeout:
        raise HTTPException(status_code=504, detail="图片加载超时")
    except requests.exceptions.RequestException as e:
        raise HTTPException(status_code=502, detail=f"图片加载失败: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/qualities")
async def get_qualities():
    """获取支持的清晰度选项"""
    return [
        {"key": "360p", "label": "360P", "description": "流畅画质"},
        {"key": "480p", "label": "480P", "description": "标清画质"},
        {"key": "720p", "label": "720P", "description": "高清画质"},
        {"key": "1080p", "label": "1080P", "description": "全高清"},
        {"key": "best", "label": "最佳", "description": "最高可用清晰度"},
        {"key": "mp3", "label": "MP3", "description": "仅提取音频"},
    ]


@app.post("/api/info")
async def get_video_info(req: VideoInfoRequest):
    """获取视频元信息"""
    if not req.url or not req.url.startswith(('http://', 'https://')):
        raise HTTPException(status_code=400, detail="请提供有效的视频链接")

    try:
        info = yt_dlp_service.get_video_info(req.url)
        # 把封面 URL 转换为代理 URL（如果需要）
        if info.get('thumbnail'):
            info['thumbnail_proxied'] = f"/api/proxy-image?url={info['thumbnail']}"
        return {"success": True, "data": info}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取视频信息失败: {str(e)}")


@app.post("/api/download")
async def create_download(req: DownloadRequest):
    """创建下载任务"""
    if not req.url or not req.url.startswith(('http://', 'https://')):
        raise HTTPException(status_code=400, detail="请提供有效的视频链接")

    active_tasks = [t for t in task_manager.list_tasks()
                    if t['status'] in ('pending', 'downloading', 'processing')]
    if len(active_tasks) >= MAX_CONCURRENT_DOWNLOADS:
        raise HTTPException(status_code=429,
                            detail=f"当前下载任务过多（{len(active_tasks)}/{MAX_CONCURRENT_DOWNLOADS}）")

    task = task_manager.create_task(req.url, req.quality)
    yt_dlp_service.start_download(task.task_id, req.url, req.quality)

    return {
        "success": True,
        "data": task.to_dict(),
        "message": "下载任务已创建",
    }


@app.post("/api/batch-download")
async def create_batch_download(req: BatchDownloadRequest):
    """批量下载"""
    if not req.urls:
        raise HTTPException(status_code=400, detail="请提供至少一个URL")

    active_tasks = [t for t in task_manager.list_tasks()
                    if t['status'] in ('pending', 'downloading', 'processing')]
    if len(active_tasks) + len(req.urls) > MAX_CONCURRENT_DOWNLOADS * 2:
        raise HTTPException(status_code=429, detail="系统繁忙，请稍后再试")

    created_tasks = []
    for url in req.urls:
        if url and url.startswith(('http://', 'https://')):
            task = task_manager.create_task(url, req.quality)
            yt_dlp_service.start_download(task.task_id, url, req.quality)
            created_tasks.append(task.to_dict())

    return {
        "success": True,
        "data": created_tasks,
        "message": f"已创建 {len(created_tasks)} 个下载任务",
    }


@app.get("/api/status/{task_id}")
async def get_status(task_id: str):
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return {"success": True, "data": task.to_dict()}


@app.get("/api/file/{task_id}")
async def get_file(task_id: str):
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    if task.status != TaskStatus.DONE:
        raise HTTPException(status_code=400, detail=f"文件尚未准备好，当前状态: {task.status.value}")
    if not task.filepath or not Path(task.filepath).exists():
        raise HTTPException(status_code=404, detail="文件不存在（可能已过期清理）")

    return FileResponse(
        path=task.filepath,
        filename=task.filename or "video.mp4",
        media_type="application/octet-stream",
    )


@app.get("/api/tasks")
async def list_all_tasks():
    return {"success": True, "data": task_manager.list_tasks()}


@app.delete("/api/tasks/{task_id}")
async def delete_task(task_id: str):
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    if task.filepath and Path(task.filepath).exists():
        try:
            os.remove(task.filepath)
        except OSError:
            pass

    task_manager.remove_task(task_id)
    return {"success": True, "message": "任务已删除"}


@app.get("/api/system-info")
async def system_info():
    """返回系统信息（FFmpeg 状态等）"""
    from config import FFMPEG_PATH
    return {
        "ffmpeg_available": FFMPEG_PATH is not None,
        "ffmpeg_path": FFMPEG_PATH,
    }


# ========== 运行入口 ==========
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
