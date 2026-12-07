"""Playwright 驱动的抖音解析器 - 真正零 Cookie 无反爬"""
import time, json, os, tempfile, threading
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple

# Playwright 懒加载（没装也不影响其他平台）
_pw = None
_pw_error = None


def _ensure_pw():
    """确保 playwright 可用，不可用返回 None"""
    global _pw, _pw_error
    if _pw is not None:
        return _pw
    try:
        from playwright.sync_api import sync_playwright
        _pw = sync_playwright
        return _pw
    except ImportError as e:
        _pw_error = str(e)
        return None


class PlaywrightDouyinParser:
    """用 Playwright 头less Chromium 模拟真实浏览器访问抖音，拿 SSR 数据 + Cookie"""

    def __init__(self):
        self._pw = _ensure_pw()
        self._ctx = None  # 复用浏览器 context（带 cookie）
        self._ctx_cookie_file: Optional[str] = None
        self._lock = threading.Lock()
        self._last_refresh = 0
        self._COOKIE_TTL = 600  # cookie 缓存 10 分钟

    @property
    def available(self) -> bool:
        return self._pw is not None

    def _ensure_ctx(self):
        """确保有一个预热好的 Playwright context（带 cookie）"""
        with self._lock:
            now = time.time()
            if self._ctx is not None and (now - self._last_refresh < self._COOKIE_TTL):
                return self._ctx
            if self._ctx is not None:
                try:
                    self._ctx.browser.close()
                except Exception:
                    pass
            self._ctx = None

            if not self._pw:
                return None

            try:
                pw = self._pw()
                browser = pw.chromium.launch(headless=True)
                ctx = browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                               "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
                    viewport={"width": 1920, "height": 1080},
                    locale="zh-CN",
                )
                page = ctx.new_page()

                # 访问 douyin.com 首页预热 cookie（Chromium 自己拿 msToken / ttwid）
                print("[PW-Douyin] 预热访问 douyin.com 首页...")
                page.goto("https://www.douyin.com/", wait_until="domcontentloaded", timeout=30000)
                time.sleep(2)
                cookies = ctx.cookies()
                print(f"[PW-Douyin] 预热完成，拿到 {len(cookies)} 个初始 cookie")

                self._ctx = ctx
                self._last_refresh = time.time()
                self._write_cookie_jar(cookies)
                return self._ctx

            except Exception as e:
                print(f"[PW-Douyin] 初始化失败: {type(e).__name__}: {str(e)[:150]}")
                self._pw_error = str(e)
                return None

    def _write_cookie_jar(self, cookies: List[Dict]) -> str:
        """把 Playwright cookie 写成 Netscape cookie 文件（给 yt-dlp 用）"""
        tmp = tempfile.NamedTemporaryFile(
            mode='w', suffix='_pw_douyin.txt', delete=False, encoding='utf-8'
        )
        tmp.write("# Netscape HTTP Cookie File\n# playwright douyin auto-generated\n")
        for c in cookies:
            domain = c.get('domain', '')
            if not domain:
                continue
            flag = "TRUE" if domain.startswith('.') else "FALSE"
            path = c.get('path', '/')
            secure = "TRUE" if c.get('secure') else "FALSE"
            expires = int(c.get('expires', 0)) if c.get('expires', 0) > 0 else 0
            tmp.write(f"{domain}\t{flag}\t{path}\t{secure}\t{expires}\t{c['name']}\t{c['value']}\n")
        tmp.close()
        self._ctx_cookie_file = tmp.name
        return tmp.name

    def get_cookie_file(self) -> Optional[str]:
        """获取 Playwright 预热出来的 cookie 文件路径（给 yt-dlp 用）"""
        self._ensure_ctx()
        return self._ctx_cookie_file

    def parse(self, url: str, download: bool = False,
              output_dir: Path = Path("downloads"),
              quality: str = "best") -> Optional[Dict[str, Any]]:
        """
        解析抖音视频 URL（Playwright 驱动）
        返回统一格式的 dict（和 yt-dlp format_info 一致）
        """
        if not self.available:
            print(f"[PW-Douyin] Playwright 不可用: {_pw_error}")
            return None

        ctx = self._ensure_ctx()
        if ctx is None:
            return None

        # 提取 aweme_id
        import re
        m = re.search(r'/video/(\d+)', url)
        if not m:
            m = re.search(r'(\d{15,})', url)
        if not m:
            print(f"[PW-Douyin] 无法从 URL 提取 aweme_id: {url}")
            return None
        aweme_id = m.group(1)
        clean_url = f"https://www.douyin.com/video/{aweme_id}"

        page = ctx.new_page()
        try:
            print(f"[PW-Douyin] 访问视频页: {clean_url}")
            page.goto(clean_url, wait_until="domcontentloaded", timeout=30000)
            time.sleep(4)  # 等 JS 渲染完

            # 方法 1: __NEXT_DATA__
            next_data_str = page.evaluate(
                "() => { const el = document.getElementById('__NEXT_DATA__'); "
                "return el ? el.textContent : null; }"
            )
            play_url = None
            title = ""
            duration = 0
            uploader = ""
            cover = ""

            if next_data_str:
                try:
                    data = json.loads(next_data_str)
                    pp = data.get('props', {}).get('pageProps', {})

                    # 尝试多种结构
                    aweme = (pp.get('awemeDetail')
                             or pp.get('itemInfo', {}).get('itemStruct')
                             or {})
                    if aweme:
                        title = aweme.get('desc', '')
                        duration_ms = aweme.get('duration', 0)
                        duration = duration_ms / 1000 if duration_ms else 0
                        author = aweme.get('author', {})
                        uploader = author.get('nickname', '') if isinstance(author, dict) else str(author)
                        v = aweme.get('video', {})
                        play_list = v.get('play_addr', {}).get('url_list', [])
                        if play_list:
                            play_url = play_list[0].replace('playwm', 'play')
                        cover_list = v.get('cover', {}).get('url_list', [])
                        cover = cover_list[0] if cover_list else ''
                except Exception as e:
                    print(f"[PW-Douyin] __NEXT_DATA__ 解析失败: {e}")

            # 方法 2: 直接 fetch aweme API（让 Playwright 的浏览器上下文自动带签名）
            if not play_url:
                try:
                    api_result = page.evaluate("""
                        async () => {
                            const url = `/aweme/v1/web/aweme/detail/?aweme_id=AWEME_ID&aid=6383&channel=channel_pc_web&version_code=280200`;
                            const res = await fetch(url, {credentials: 'include'});
                            if (!res.ok) return null;
                            return await res.json();
                        }
                    """.replace('AWEME_ID', aweme_id))
                    if api_result and api_result.get('aweme_detail'):
                        d = api_result['aweme_detail']
                        title = title or d.get('desc', '')
                        v = d.get('video', {})
                        play_list = v.get('play_addr', {}).get('url_list', [])
                        if play_list:
                            play_url = play_list[0].replace('playwm', 'play')
                        duration_ms = d.get('duration', 0)
                        duration = duration or (duration_ms / 1000 if duration_ms else 0)
                        author = d.get('author', {})
                        uploader = uploader or (author.get('nickname', '') if isinstance(author, dict) else '')
                except Exception as e:
                    print(f"[PW-Douyin] aweme API fetch 失败: {e}")

            # 方法 3: 从页面 HTML 直接搜
            if not play_url:
                html = page.content()
                for pat in [r'"playwm"\s*:\s*"([^"]+)"',
                            r'play_addr[^}]*url_list[^]]*\[1?\]\s*:\s*"([^"]+)"',
                            r'"play"\s*:\s*"([^"]+)"']:
                    m2 = re.search(pat, html)
                    if m2:
                        play_url = m2.group(1).replace('playwm', 'play')
                        break

            cookies_after = ctx.cookies()
            self._write_cookie_jar(cookies_after)

            if not play_url:
                print(f"[PW-Douyin] ❌ 没能拿到 play_url")
                # 打印页面上的前 500 字符方便 debug
                text_content = page.evaluate("() => document.body?.innerText?.substring(0, 500)")
                if text_content:
                    print(f"[PW-Douyin] 页面文本片段: {text_content[:200]}")
                return None

            result = {
                'aweme_id': aweme_id,
                'title': title,
                'duration': duration,
                'duration_string': self._fmt_dur(duration),
                'uploader': uploader,
                'thumbnail': cover,
                'play_url': play_url,
                'webpage_url': clean_url,
                'extractor': 'douyin (Playwright)',
            }

            # 下载（如果需要）
            if download:
                self._download_play_url(play_url, result, output_dir)

            print(f"[PW-Douyin] ✅ 成功! title={title[:40]}, play_url={play_url[:80]}...")
            return result

        except Exception as e:
            print(f"[PW-Douyin] ❌ 解析异常: {type(e).__name__}: {str(e)[:200]}")
            return None
        finally:
            try:
                page.close()
            except Exception:
                pass

    def _download_play_url(self, play_url: str, info: Dict[str, Any], output_dir: Path):
        """从直链下载"""
        import requests
        safe = re.sub(r'[\\/:*?"<>|]', '', info.get('title', info['aweme_id'])).strip().replace(' ', '_') or 'douyin'
        fname = f"{safe}_{info['aweme_id']}.mp4"
        fpath = output_dir / fname
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": info.get('webpage_url', 'https://www.douyin.com/'),
        }
        with requests.get(play_url, headers=headers, stream=True, timeout=180) as r:
            r.raise_for_status()
            with open(fpath, 'wb') as f:
                for chunk in r.iter_content(65536):
                    f.write(chunk)
        info['filename'] = fname
        info['filepath'] = str(fpath)

    @staticmethod
    def _fmt_dur(seconds) -> str:
        if not seconds:
            return ""
        seconds = int(seconds)
        h, rem = divmod(seconds, 3600)
        m, s = divmod(rem, 60)
        return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


# 单例
_pw_douyin: Optional[PlaywrightDouyinParser] = None


def get_pw_douyin() -> Optional[PlaywrightDouyinParser]:
    global _pw_douyin
    if _pw_douyin is None:
        _pw_douyin = PlaywrightDouyinParser()
    return _pw_douyin if _pw_douyin.available else None
