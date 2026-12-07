"""全局配置"""
import os
import shutil
from pathlib import Path

# 下载目录
BASE_DIR = Path(__file__).resolve().parent
DOWNLOAD_DIR = BASE_DIR / "downloads"
DOWNLOAD_DIR.mkdir(exist_ok=True)

# 最大并发下载数
MAX_CONCURRENT_DOWNLOADS = 5

# 单个文件最大大小限制（GB）
MAX_FILE_SIZE_GB = 50

# 下载文件过期时间（小时）
FILE_EXPIRE_HOURS = 24

# 允许的清晰度选项
QUALITY_MAP = {
    "360p": "bestvideo[height<=360]+bestaudio/best[height<=360]",
    "480p": "bestvideo[height<=480]+bestaudio/best[height<=480]",
    "720p": "bestvideo[height<=720]+bestaudio/best[height<=720]",
    "1080p": "bestvideo[height<=1080]+bestaudio/best[height<=1080]",
    "best": "bestvideo*+bestaudio/best",
    "mp3": "bestaudio/best",
}

# ========== FFmpeg 查找逻辑 ==========

def _find_ffmpeg() -> str | None:
    """尝试查找系统中的 FFmpeg"""
    # 1. 环境变量
    env_path = os.environ.get("FFMPEG_PATH")
    if env_path and Path(env_path).exists():
        return env_path

    # 2. PATH 中查找
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        return ffmpeg

    # 3. imageio-ffmpeg 包（如果已安装）
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and Path(exe).exists():
            return exe
    except ImportError:
        pass

    # 4. 常见 Windows 安装路径
    common_paths = [
        r"C:\ffmpeg\bin\ffmpeg.exe",
        r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
        r"C:\ProgramData\chocolatey\bin\ffmpeg.exe",
        str(Path.home() / "scoop" / "apps" / "ffmpeg" / "current" / "bin" / "ffmpeg.exe"),
    ]
    for p in common_paths:
        if Path(p).exists():
            return p

    return None

# 全局 FFmpeg 路径（首次调用时查找）
FFMPEG_PATH = _find_ffmpeg()
print(f"[Config] FFmpeg path: {FFMPEG_PATH or 'NOT FOUND'}")

# 下载后合并到 MP4
MERGE_OUTPUT_FORMAT = "mp4"

# ========== Cookie 配置 ==========
# 方案 1: 浏览器自动读取（Chrome / Edge / Firefox / Safari / Opera）
# Windows 上 Chrome 80+ 的 cookie 用 DPAPI 加密，某些环境（非交互式会话、沙箱）会解密失败
# 默认关闭，需要 cookie 的用户可手动开启或使用方案 2
COOKIE_BROWSER = os.environ.get("COOKIE_BROWSER", None)

# 方案 2: 显式 cookie 文件（Netscape 格式，优先于浏览器自动读取）
# 例如把浏览器导出的 cookies.txt 放到 backend/ 下，然后设置 COOKIE_FILE=cookies.txt
COOKIE_FILE = os.environ.get("COOKIE_FILE", None)
if COOKIE_FILE and not COOKIE_FILE.startswith('/'):
    COOKIE_FILE = str(BASE_DIR / COOKIE_FILE)
print(f"[Config] Cookie browser: {COOKIE_BROWSER}, file: {COOKIE_FILE}")
