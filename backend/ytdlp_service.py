"""yt-dlp 核心服务封装 - 多层 fallback + 抖音无 Cookie 支持"""
import os, re, json, tempfile
import subprocess, threading, time, shutil
from pathlib import Path
from typing import Dict, Any, Optional, Callable, Tuple, List
from urllib.parse import urlparse, parse_qs

import yt_dlp
from yt_dlp.utils import DownloadError, ExtractorError

from config import (DOWNLOAD_DIR, QUALITY_MAP, FFMPEG_PATH,
                    MERGE_OUTPUT_FORMAT, COOKIE_FILE, COOKIE_BROWSER)
from task_manager import task_manager, TaskStatus


class YtDlpService:
    """yt-dlp 服务封装 - 带多层自动降级策略"""

    def __init__(self):
        self._ensure_ffmpeg()
        # 启动时预热浏览器 cookie
        self._cached_cookie_file: Optional[str] = None
        self._last_cookie_refresh = 0
        self._try_extract_browser_cookies()

    # ================ Cookie 多层获取 ================

    def _is_douyin_url(self, url: str) -> bool:
        return any(x in url for x in ['douyin.com', 'iesdouyin.com', 'v.douyin.com'])

    def _try_extract_browser_cookies(self) -> Optional[str]:
        """
        从浏览器自动提取 cookie，返回 Netscape 格式临时文件路径。
        多层尝试：
          1. COOKIE_FILE 显式配置
          2. browser-cookie3（绕过 sqlite 文件锁）
          3. yt-dlp cookiesfrombrowser（运行时自动读）
        """
        # 1) 显式 cookie 文件
        if COOKIE_FILE and Path(COOKIE_FILE).exists():
            print(f"[cookie] 使用显式 cookie 文件: {COOKIE_FILE}")
            self._cached_cookie_file = COOKIE_FILE
            return COOKIE_FILE

        # 2) browser-cookie3
        try:
            import browser_cookie3
            for browser_fn, browser_name in [
                (browser_cookie3.chrome, 'chrome'),
                (browser_cookie3.edge, 'edge'),
                (browser_cookie3.firefox, 'firefox'),
            ]:
                try:
                    cj = browser_fn()  # 拿所有 cookie
                    cookies = list(cj)
                    if cookies:
                        path = self._write_netscape_cookies(cookies, browser_name)
                        print(f"[cookie] browser-cookie3.{browser_name}: 写出 {len(cookies)} 个 cookie 到 {path}")
                        self._cached_cookie_file = path
                        self._last_cookie_refresh = time.time()
                        return path
                except Exception as e:
                    print(f"[cookie] browser-cookie3.{browser_name} 失败: {type(e).__name__}")
        except ImportError:
            print("[cookie] browser-cookie3 未安装")

        return None

    @staticmethod
    def _write_netscape_cookies(cookies: list, label: str) -> str:
        """把 browser-cookie3 的 Cookie 对象列表写成 Netscape 格式文件"""
        tmp = tempfile.NamedTemporaryFile(
            mode='w', suffix=f'_{label}.txt', delete=False, encoding='utf-8'
        )
        tmp.write("# Netscape HTTP Cookie File\n")
        tmp.write("# 自动生成，请勿手动编辑\n")
        seen = set()
        for c in cookies:
            key = (c.domain, c.name)
            if key in seen:
                continue
            seen.add(key)
            flag = "TRUE" if (c.domain or "").startswith(".") else "FALSE"
            path = c.path or "/"
            secure = "TRUE" if c.secure else "FALSE"
            expires = int(c.expires) if c.expires else 0
            try:
                tmp.write(f"{c.domain or ''}\t{flag}\t{path}\t{secure}\t{expires}\t{c.name}\t{c.value}\n")
            except Exception:
                pass
        tmp.close()
        return tmp.name

    def _get_cookie_file_for_url(self, url: str) -> Optional[str]:
        """针对一个 URL 返回合适的 cookie 文件路径（可能刷新）"""
        now = time.time()
        if self._cached_cookie_file and (now - self._last_cookie_refresh < 600):
            return self._cached_cookie_file
        return self._try_extract_browser_cookies()

    # ================ 抖音专用：DouyinSolver fallback ================

    def _try_playwright_douyin(self, url: str, download: bool = False,
                               output_dir: Path = DOWNLOAD_DIR) -> Optional[Dict[str, Any]]:
        """用浏览器自动化解析抖音（零 Cookie 终极方案，优先 Selenium）"""
        try:
            from douyin_resolver import get_pw_douyin
            pw = get_pw_douyin()
            if not pw:
                return None
            result = pw.parse(url, download=False)
            return result
        except Exception as e:
            print(f"[yt-dlp] Douyin 浏览器 fallback 异常: {type(e).__name__}: {str(e)[:150]}")
            return None

    def _try_douyin_solver(self, url: str, download: bool = False,
                           output_dir: Path = DOWNLOAD_DIR,
                           quality: str = "best") -> Optional[Dict[str, Any]]:
        """尝试用 DouyinSolver 解析/下载抖音视频（零 cookie 方案）"""
        try:
            from douyin_downloader import DouyinDownloader
        except ImportError:
            return None

        try:
            dl = DouyinDownloader(timeout=20)
            # DouyinSolver 只认识 video/xxx 或纯 aweme_id
            aweme_match = re.search(r'/video/(\d+)', url)
            if not aweme_match:
                aweme_match = re.search(r'(\d{15,})', url)
            if aweme_match:
                clean_url = f"https://www.douyin.com/video/{aweme_match.group(1)}"
            else:
                clean_url = url

            info = dl.parse(clean_url)
            result: Dict[str, Any] = {
                'aweme_id': info.aweme_id,
                'title': info.title or '',
                'uploader': info.author or '',
                'thumbnail': info.cover or '',
                'duration': (info.duration or 0) / 1000,
                'duration_string': self._fmt_dur((info.duration or 0) / 1000),
                'webpage_url': f"https://www.douyin.com/video/{info.aweme_id}",
                'extractor': 'douyin (DouyinSolver)',
                'formats': [],
                'play_url': info.play_url,
            }

            if download and info.play_url:
                from pathlib import Path as P
                safe_title = self._sanitize_filename(info.title or info.aweme_id)
                filename = f"{safe_title}_{info.aweme_id}.mp4"
                filepath = output_dir / filename
                import requests as req
                headers = {
                    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15",
                    "Referer": clean_url,
                }
                r = req.get(info.play_url, headers=headers, stream=True, timeout=120)
                r.raise_for_status()
                with open(filepath, 'wb') as f:
                    for chunk in r.iter_content(8192):
                        f.write(chunk)
                result['filename'] = filename
                result['filepath'] = str(filepath)

            return result
        except Exception as e:
            print(f"[DouyinSolver] 失败: {type(e).__name__}: {str(e)[:150]}")
            return None

    # ================ FFmpeg 保证 ================

    def _ensure_ffmpeg(self):
        if FFMPEG_PATH:
            ffmpeg_dir = str(Path(FFMPEG_PATH).parent)
            os.environ["PATH"] = ffmpeg_dir + os.pathsep + os.environ.get("PATH", "")
            print(f"[yt-dlp] FFmpeg: {FFMPEG_PATH}")
            return
        print("[yt-dlp] ⚠️ FFmpeg 未安装")

    # ================ URL 归一化 ================

    def normalize_url(self, url: str) -> Tuple[str, bool]:
        if not url or not url.startswith(('http://', 'https://')):
            return url, False
        original = url
        parsed = urlparse(url)
        host = parsed.netloc.replace('www.', '').lower()
        path = parsed.path.lower()
        qs = parse_qs(parsed.query)

        if 'douyin.com' in host or 'iesdouyin.com' in host:
            modal_id = qs.get('modal_id', [None])[0]
            if modal_id:
                url = f"https://www.douyin.com/video/{modal_id}"
            if '/share/video/' in path:
                m = re.search(r'/share/video/(\d+)', path)
                if m:
                    url = f"https://www.douyin.com/video/{m.group(1)}"
            if 'iesdouyin.com' in host:
                m = re.search(r'video/(\d+)', path)
                if m:
                    url = f"https://www.douyin.com/video/{m.group(1)}"

        changed = url != original
        if changed:
            print(f"[yt-dlp] 归一化: {original[:60]}... -> {url[:60]}...")
        return url, changed

    @staticmethod
    def _validate_url_before_parse(url: str) -> Optional[str]:
        """
        在调 yt-dlp 之前快速做一些静态校验，直接返回错误消息（避免 yt-dlp 挂 30s 才报错）。
        返回 None 表示校验通过。
        """
        try:
            host = urlparse(url).netloc.lower()
        except Exception:
            return None

        # ===== YouTube: 校验视频 ID 长度 =====
        if 'youtube.com' in host or 'youtu.be' in host:
            vid = None
            if 'youtu.be' in host:
                # https://youtu.be/XXXXXXX
                parts = urlparse(url).path.strip('/').split('/')
                vid = parts[0] if parts else None
            else:
                qs = parse_qs(urlparse(url).query)
                vid = qs.get('v', [None])[0]
            if vid:
                # YouTube ID 必须正好 11 位，[A-Za-z0-9_-]
                if len(vid) != 11:
                    return (
                        f"YouTube 视频 ID 无效（{len(vid)} 位），完整 ID 应为 11 位字符。\n"
                        f"你粘贴的链接视频 ID 是 '{vid}'，很可能复制时被截断了。\n"
                        f"请重新从浏览器地址栏复制完整链接。"
                    )
                if not re.fullmatch(r'[A-Za-z0-9_-]{11}', vid):
                    return f"YouTube 视频 ID '{vid}' 格式不正确，请检查链接。"
        return None

    # ================ yt-dlp opts 组装 ================

    def _build_ydl_opts(self, url: str, extra: Optional[Dict] = None,
                        use_cookies: bool = True) -> Dict[str, Any]:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                          'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
            'Referer': self._guess_referer(url),
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        }
        opts: Dict[str, Any] = {
            'quiet': True,
            'http_headers': headers,
            'retries': 3,
            'overwrites': True,
        }

        if use_cookies:
            cookie_file = self._get_cookie_file_for_url(url)
            if cookie_file and Path(cookie_file).exists():
                opts['cookiefile'] = cookie_file
            elif COOKIE_BROWSER:
                opts['cookiesfrombrowser'] = (COOKIE_BROWSER,)

        if FFMPEG_PATH:
            ffmpeg_dir = str(Path(FFMPEG_PATH).parent)
            os.environ["PATH"] = ffmpeg_dir + os.pathsep + os.environ.get("PATH", "")
            opts['ffmpeg_location'] = FFMPEG_PATH

        if extra:
            opts.update(extra)
        return opts

    # ================ 核心解析（多层 fallback）============

    def get_video_info(self, url: str) -> Dict[str, Any]:
        """解析视频信息 - 带多层自动降级"""
        url, _ = self.normalize_url(url)
        is_douyin = self._is_douyin_url(url)

        # 前置校验：避免 yt-dlp 挂 30s 才报错
        pre_err = self._validate_url_before_parse(url)
        if pre_err:
            raise ValueError(pre_err)

        errors: List[str] = []

        # --- 方案 1: yt-dlp 带 cookie ---
        opts1 = self._build_ydl_opts(url, {'skip_download': True, 'extract_flat': False},
                                      use_cookies=True)
        try:
            with yt_dlp.YoutubeDL(opts1) as ydl:
                info = ydl.extract_info(url, download=False)
                return self._format_info(info)
        except Exception as e:
            errors.append(f"yt-dlp(cookie): {str(e)[:150]}")

        # --- 方案 2: yt-dlp 不带 cookie（降级）---
        opts2 = self._build_ydl_opts(url, {'skip_download': True, 'extract_flat': False},
                                      use_cookies=False)
        try:
            with yt_dlp.YoutubeDL(opts2) as ydl:
                info = ydl.extract_info(url, download=False)
                return self._format_info(info)
        except Exception as e:
            errors.append(f"yt-dlp(无cookie): {str(e)[:150]}")

        # --- 方案 3: Playwright 真实浏览器（仅抖音，零 Cookie）---
        if is_douyin:
            pw_result = self._try_playwright_douyin(url, download=False)
            if pw_result:
                print("[yt-dlp] ✅ Playwright fallback 成功!")
                return self._wrap_pw_result(pw_result, url)
            errors.append("Playwright: 也失败")

        # --- 方案 4: DouyinSolver（仅抖音，作为 Playwright 后备）---
        if is_douyin:
            result = self._try_douyin_solver(url, download=False)
            if result:
                print("[yt-dlp] ✅ DouyinSolver fallback 成功!")
                return self._wrap_pw_result(result, url)
            errors.append("DouyinSolver: 也失败")

        # --- 所有方案失败 ---
        # 找到 errors 里第一条 cookie 相关错误给 _friendly_error
        cookie_like_error = None
        for e in errors:
            if self._is_cookie_error(e) or 'douyin' in url.lower():
                cookie_like_error = e
                break
        final_err = cookie_like_error or errors[-1] if errors else "未知错误"
        raise ValueError(self._friendly_error(final_err, url))

    def _wrap_pw_result(self, r: Dict[str, Any], url: str) -> Dict[str, Any]:
        """把 Playwright/DouyinSolver 返回包装成统一 format"""
        return {
            'id': r.get('aweme_id'),
            'title': r.get('title', ''),
            'duration': r.get('duration'),
            'duration_string': r.get('duration_string'),
            'uploader': r.get('uploader'),
            'thumbnail': r.get('thumbnail') or r.get('cover'),
            'webpage_url': r.get('webpage_url', url),
            'extractor': r.get('extractor', 'douyin'),
            'formats': [],
            '_douyin_play_url': r.get('play_url'),
        }

    # ================ 下载（多层 fallback）============

    def start_download(self, task_id: str, url: str, quality: str = "best",
                       progress_callback: Optional[Callable] = None) -> None:
        thread = threading.Thread(
            target=self._download_worker,
            args=(task_id, url, quality, progress_callback), daemon=True,
        )
        thread.start()

    @staticmethod
    def _snapshot_downloads() -> Dict[str, float]:
        """拍快照：返回 {绝对路径: 修改时间}"""
        snap: Dict[str, float] = {}
        if DOWNLOAD_DIR.exists():
            for p in DOWNLOAD_DIR.iterdir():
                if p.is_file():
                    try:
                        snap[str(p.resolve())] = p.stat().st_mtime
                    except OSError:
                        pass
        return snap

    @staticmethod
    def _find_new_files(before: Dict[str, float], after: Dict[str, float]) -> List[Path]:
        """对比前后快照，找出新增或修改的文件（mp4/mkv/webm/mp3 等视频文件）"""
        video_exts = {'.mp4', '.mkv', '.webm', '.flv', '.mov', '.ts', '.m4v', '.mp3', '.m4a', '.wav', '.opus'}
        new_files: List[Path] = []
        for path, mtime in after.items():
            ext = Path(path).suffix.lower()
            if ext not in video_exts:
                continue
            if path not in before or before[path] < mtime:
                new_files.append(Path(path))
        # 按修改时间倒序，最新的排最前
        new_files.sort(key=lambda p: p.stat().st_mtime if p.exists() else 0, reverse=True)
        return new_files

    def _download_worker(self, task_id: str, url: str, quality: str,
                         progress_callback: Optional[Callable]) -> None:
        url, _ = self.normalize_url(url)

        # 前置校验：无效 URL 直接失败，不走下载流程
        pre_err = self._validate_url_before_parse(url)
        if pre_err:
            task_manager.update_task(
                task_id, status=TaskStatus.FAILED,
                error=pre_err, completed_at=time.time(),
            )
            return

        task_manager.update_task(task_id, status=TaskStatus.DOWNLOADING, started_at=time.time())
        is_douyin = self._is_douyin_url(url)

        # 下载前拍快照
        snap_before = self._snapshot_downloads()

        try:
            # 先尝试 DouyinSolver（抖音）
            if is_douyin:
                info = self._try_douyin_solver(url, download=False)
                if info and info.get('play_url'):
                    self._do_download_play_url(task_id, info['play_url'], info, quality)
                    return

            # 先拿元信息
            meta = self.get_video_info(url)
            safe_title = self._sanitize_filename(meta.get('title', 'video'))

            # 如果 get_video_info 返回的是 DouyinSolver 包装结果，直接用 _douyin_play_url 下载
            if meta.get('_douyin_play_url'):
                self._do_download_play_url(task_id, meta['_douyin_play_url'],
                                            meta, quality, safe_title)
                return

            # 构造输出模板（playlist 也用单集级 id）
            outtmpl = str(DOWNLOAD_DIR / f"{safe_title}_%(id)s.%(ext)s")

            format_selector = QUALITY_MAP.get(quality, QUALITY_MAP["best"])
            extra: Dict[str, Any] = {
                'format': format_selector, 'outtmpl': outtmpl,
                'progress_hooks': [self._make_progress_hook(task_id, progress_callback)],
                'noplaylist': True,   # 关键：playlist 只下载第一集，避免一次下几十集
            }
            if quality == "mp3":
                extra['postprocessors'] = [{
                    'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3', 'preferredquality': '192',
                }]
            else:
                extra['merge_output_format'] = MERGE_OUTPUT_FORMAT

            # 带 cookie 试一次
            ydl_opts = self._build_ydl_opts(url, extra, use_cookies=True)
            try:
                self._do_yt_dlp_download(task_id, ydl_opts, url, quality, snap_before)
                return
            except Exception as e:
                print(f"[yt-dlp] 带 cookie 下载失败: {str(e)[:100]}，降级重试...")

            # 不带 cookie 再试
            ydl_opts_no = self._build_ydl_opts(url, extra, use_cookies=False)
            self._do_yt_dlp_download(task_id, ydl_opts_no, url, quality, snap_before)

        except Exception as e:
            task_manager.update_task(
                task_id, status=TaskStatus.FAILED,
                error=self._friendly_error(str(e), url),
                completed_at=time.time(),
            )

    def _do_yt_dlp_download(self, task_id, ydl_opts, url, quality, snap_before):
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)

        # 下载后拍快照，对比找出真实新文件
        snap_after = self._snapshot_downloads()
        new_files = self._find_new_files(snap_before, snap_after)

        final_path: Optional[Path] = None

        # 1) 优先用快照对比找到的文件
        if new_files:
            # 如果是 mp3 请求，优先选 mp3
            if quality == "mp3":
                mp3_files = [f for f in new_files if f.suffix.lower() == '.mp3']
                if mp3_files:
                    final_path = mp3_files[0]
            if not final_path:
                final_path = new_files[0]
            print(f"[yt-dlp] 快照匹配到: {final_path.name}")

        # 2) fallback: prepare_filename
        if not final_path:
            filename = ydl.prepare_filename(info)
            if quality == "mp3":
                mp3_candidate = Path(str(filename).rsplit('.', 1)[0] + '.mp3')
                if mp3_candidate.exists():
                    final_path = mp3_candidate
            if not final_path and Path(filename).exists():
                final_path = Path(filename)

        # 3) 最后兜底：扫 downloads 目录最新的文件
        if not final_path:
            all_videos = sorted(
                [p for p in DOWNLOAD_DIR.iterdir() if p.is_file()
                 and p.suffix.lower() in {'.mp4', '.mkv', '.webm', '.mp3'}],
                key=lambda p: p.stat().st_mtime, reverse=True,
            )
            if all_videos:
                final_path = all_videos[0]
                print(f"[yt-dlp] 兜底匹配到最新文件: {final_path.name}")

        if not final_path:
            raise FileNotFoundError(f"下载完成但找不到输出文件，目录: {DOWNLOAD_DIR}")

        task_manager.update_task(
            task_id, status=TaskStatus.DONE, progress=100.0,
            filename=final_path.name,
            filepath=str(final_path.resolve()),
            title=info.get('title'), completed_at=time.time(),
        )

    def _do_download_play_url(self, task_id, play_url, info, quality="best", safe_title=None):
        """直接从直链下载（抖音 fallback 用）"""
        import requests as req
        if not safe_title:
            safe_title = self._sanitize_filename(info.get('title', info.get('id') or info.get('aweme_id', 'video')))
        video_id = info.get('id') or info.get('aweme_id', 'video')
        filename = f"{safe_title}_{video_id}.mp4"
        filepath = DOWNLOAD_DIR / filename
        # 确保 downloads 目录存在
        filepath.parent.mkdir(parents=True, exist_ok=True)

        headers = {
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15",
            "Referer": info.get('webpage_url', f"https://www.douyin.com/video/{video_id}"),
        }
        print(f"[yt-dlp] 直链下载: {filename} → {play_url[:80]}...")
        with req.get(play_url, headers=headers, stream=True, timeout=180) as r:
            r.raise_for_status()
            total = int(r.headers.get('content-length', 0))
            downloaded = 0
            with open(filepath, 'wb') as f:
                for chunk in r.iter_content(65536):
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total > 0:
                        task_manager.set_progress(task_id, downloaded / total * 100)

        task_manager.update_task(
            task_id, status=TaskStatus.DONE, progress=100.0,
            filename=filename, filepath=str(filepath),
            title=info.get('title'), completed_at=time.time(),
        )

    # ================ 错误信息美化 ================

    @staticmethod
    def _is_cookie_error(raw: str) -> bool:
        low = raw.lower()
        return any(kw in low for kw in [
            'dpapi', 'fresh cookies', 'need cookie',
            'decrypt', 'cookie required',
        ])

    def _friendly_error(self, raw: str, url: str = "") -> str:
        msg = raw.strip()
        low = msg.lower()

        if "unsupported url" in low:
            return (f"不支持的视频链接：{url[:60]}\n"
                    f"yt-dlp 还不认识这种 URL 格式。"
                    f"请换一个标准视频页链接。")

        if self._is_cookie_error(msg):
            if self._is_douyin_url(url):
                return (
                    "抖音需要浏览器 Cookie 才能下载。请按以下任一方式解决：\n"
                    "\n"
                    "方式 1（最推荐）：完全退出 Chrome，然后在终端运行后端，"
                    "浏览器 Cookie 就会被自动读取。\n"
                    "\n"
                    "方式 2（稳定）：用浏览器插件（如 Cookie-Editor）"
                    "把抖音的 Cookie 导出为 Netscape 格式，"
                    "保存为 backend/cookies.txt，"
                    "重启后端后设置环境变量 COOKIE_FILE=cookies.txt。\n"
                    "\n"
                    "方式 3（最简单）：在 Chrome 里访问抖音并登录，"
                    "然后关闭后端再重新启动一次，"
                    "后端会自动从 Chrome 读取 Cookie。"
                )
            return (
                "该平台需要浏览器 Cookie 才能访问。\n"
                "请在 Chrome 中先打开并登录该网站，然后重启后端，"
                "系统会自动读取浏览器 Cookie。"
            )

        if "ffmpeg" in low:
            return msg + "\n💡 提示：运行 `pip install imageio-ffmpeg` 安装 FFmpeg"
        if "404" in low or "not found" in low:
            return "视频不存在或已被删除/设为私密。"
        return msg

    # ================ 工具方法 ================

    @staticmethod
    def _guess_referer(url: str) -> str:
        if 'bilibili.com' in url: return 'https://www.bilibili.com/'
        if 'youtube.com' in url or 'youtu.be' in url: return 'https://www.youtube.com/'
        if 'douyin.com' in url or 'iesdouyin.com' in url: return 'https://www.douyin.com/'
        if 'tiktok.com' in url: return 'https://www.tiktok.com/'
        if 'twitter.com' in url or 'x.com' in url: return 'https://twitter.com/'
        if 'instagram.com' in url: return 'https://www.instagram.com/'
        if 'kuaishou.com' in url: return 'https://www.kuaishou.com/'
        return ''

    def _make_progress_hook(self, task_id, callback=None) -> Callable:
        def hook(d):
            if d['status'] == 'downloading':
                try:
                    task_manager.set_progress(task_id, float(d.get('_percent_str', '0').strip('%')))
                except ValueError:
                    pass
            elif d['status'] == 'finished':
                task_manager.set_progress(task_id, 100.0)
                task_manager.update_task(task_id, status=TaskStatus.PROCESSING)
        return hook

    def _format_info(self, info) -> Dict[str, Any]:
        # playlist 顶层字段不完整，从 entries[0] 兜底拿 thumbnail
        thumbnail = info.get('thumbnail')
        title = info.get('title')
        uploader = info.get('uploader') or info.get('channel')
        entry_id = info.get('id')

        if not thumbnail and info.get('_type') == 'playlist':
            entries = info.get('entries') or []
            if entries:
                first = entries[0]
                if isinstance(first, dict):
                    thumbnail = first.get('thumbnail')
                    if not thumbnail:
                        thumbs = first.get('thumbnails') or []
                        if thumbs:
                            thumbnail = thumbs[0].get('url')
            if not thumbnail:
                thumbs = info.get('thumbnails') or []
                if thumbs:
                    thumbnail = thumbs[0].get('url')

        # 也尝试 thumbnails 列表兜底
        if not thumbnail:
            thumbs = info.get('thumbnails') or []
            if thumbs:
                thumbnail = thumbs[0].get('url')

        formats = []
        for f in info.get('formats', []):
            if (f.get('vcodec', 'none') != 'none' or f.get('acodec') != 'none'):
                formats.append({
                    'format_id': f.get('format_id'), 'resolution': f.get('resolution'),
                    'height': f.get('height'), 'ext': f.get('ext'),
                    'filesize': f.get('filesize') or f.get('filesize_approx'),
                })
        return {
            'id': entry_id, 'title': title,
            'duration': info.get('duration'),
            'duration_string': info.get('duration_string') or self._fmt_dur(info.get('duration')),
            'uploader': uploader,
            'upload_date': info.get('upload_date'),
            'thumbnail': thumbnail,
            'webpage_url': info.get('webpage_url'),
            'extractor': info.get('extractor'),
            'formats': formats[:30],
            'is_playlist': info.get('_type') == 'playlist',
        }

    @staticmethod
    def _fmt_dur(seconds):
        if not seconds: return ""
        seconds = int(seconds)
        h, rem = divmod(seconds, 3600)
        m, s = divmod(rem, 60)
        return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"

    @staticmethod
    def _sanitize_filename(name: str) -> str:
        name = re.sub(r'[\\/:*?"<>|]', '', name).strip().replace(' ', '_')
        return (name[:100] or 'video')


yt_dlp_service = YtDlpService()
