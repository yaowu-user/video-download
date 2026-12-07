"""Selenium + 系统Chrome 的抖音解析器 - 真正零 Cookie 无反爬"""
import time, json, re, tempfile, threading
from pathlib import Path
from typing import Dict, Any, Optional, List

_pw = None  # 兼容旧变量名
_pw_error = None


class SeleniumDouyinParser:
    """Selenium headless Chrome 解析抖音"""

    def __init__(self):
        self._driver = None
        self._cookie_cache_file: Optional[str] = None
        self._lock = threading.Lock()
        self._last_refresh = 0
        self._COOKIE_TTL = 600

    @property
    def available(self) -> bool:
        try:
            import selenium
            from webdriver_manager.chrome import ChromeDriverManager
            return True
        except ImportError:
            return False

    def _get_driver(self):
        """获取或创建一个 Selenium headless Chrome driver"""
        if self._driver is not None:
            try:
                # 测试 driver 还活着
                self._driver.title
                return self._driver
            except Exception:
                self._driver = None

        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options
            from selenium.webdriver.chrome.service import Service
            from webdriver_manager.chrome import ChromeDriverManager
        except ImportError as e:
            global _pw_error
            _pw_error = str(e)
            return None

        try:
            chrome_options = Options()
            chrome_options.add_argument('--headless=new')
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--lang=zh-CN')
            chrome_options.add_argument(
                '--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36'
            )
            # 反反爬
            chrome_options.add_experimental_option('excludeSwitches', ['enable-automation'])
            chrome_options.add_experimental_option('useAutomationExtension', False)

            service = Service(ChromeDriverManager().install())
            self._driver = webdriver.Chrome(service=service, options=chrome_options)
            # 去掉 webdriver 标记
            self._driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                'source': 'Object.defineProperty(navigator, "webdriver", {get: () => undefined})'
            })

            # 预热：访问首页拿初始 cookie
            print("[SE-Douyin] 预热访问 douyin.com...")
            self._driver.get("https://www.douyin.com/")
            time.sleep(3)
            cookies = self._driver.get_cookies()
            print(f"[SE-Douyin] 预热完成，初始 cookie: {len(cookies)} 个")
            self._last_refresh = time.time()
            self._write_cookie_jar(cookies)
            return self._driver

        except Exception as e:
            print(f"[SE-Douyin] driver 创建失败: {type(e).__name__}: {str(e)[:150]}")
            return None

    def _write_cookie_jar(self, cookies: List[Dict]) -> str:
        """把 Selenium cookie 写成 Netscape cookie 文件"""
        tmp = tempfile.NamedTemporaryFile(
            mode='w', suffix='_se_douyin.txt', delete=False, encoding='utf-8'
        )
        tmp.write("# Netscape HTTP Cookie File\n# selenium douyin auto-generated\n")
        for c in cookies:
            domain = c.get('domain', '')
            if not domain:
                continue
            flag = "TRUE" if domain.startswith('.') else "FALSE"
            path = c.get('path', '/')
            secure = "TRUE" if c.get('secure') else "FALSE"
            expiry = c.get('expiry', 0)
            expires = int(expiry) if expiry and expiry > 0 else 0
            tmp.write(f"{domain}\t{flag}\t{path}\t{secure}\t{expires}\t{c['name']}\t{c['value']}\n")
        tmp.close()
        self._cookie_cache_file = tmp.name
        return tmp.name

    def get_cookie_file(self) -> Optional[str]:
        self._get_driver()
        return self._cookie_cache_file

    def parse(self, url: str, download: bool = False,
              output_dir: Path = Path("downloads")) -> Optional[Dict[str, Any]]:
        """解析抖音视频"""
        import re as _re
        m = _re.search(r'/video/(\d+)', url)
        if not m:
            m = _re.search(r'(\d{15,})', url)
        if not m:
            return None
        aweme_id = m.group(1)
        clean_url = f"https://www.douyin.com/video/{aweme_id}"

        driver = self._get_driver()
        if driver is None:
            return None

        try:
            print(f"[SE-Douyin] 访问视频页: {clean_url}")
            driver.get(clean_url)
            time.sleep(5)  # 等 JS 完全渲染

            play_url = None
            title = ""
            duration = 0
            uploader = ""
            cover = ""

            # 方法 1: __NEXT_DATA__
            try:
                next_el = driver.find_element('id', '__NEXT_DATA__')
                next_str = next_el.get_attribute('textContent')
                if next_str:
                    data = json.loads(next_str)
                    pp = data.get('props', {}).get('pageProps', {})
                    aweme = (pp.get('awemeDetail')
                             or pp.get('itemInfo', {}).get('itemStruct')
                             or {})
                    if aweme:
                        title = aweme.get('desc', '')
                        duration_ms = aweme.get('duration', 0)
                        duration = duration_ms / 1000 if duration_ms else 0
                        author = aweme.get('author', {})
                        uploader = author.get('nickname', '') if isinstance(author, dict) else ''
                        v = aweme.get('video', {})
                        play_list = v.get('play_addr', {}).get('url_list', [])
                        if play_list:
                            play_url = play_list[0].replace('playwm', 'play')
                        cover_list = v.get('cover', {}).get('url_list', [])
                        cover = cover_list[0] if cover_list else ''
            except Exception as e:
                print(f"[SE-Douyin] __NEXT_DATA__ 失败: {type(e).__name__}")

            # 方法 2: 从页面 HTML 直接搜
            if not play_url:
                html = driver.page_source
                for pat in [r'"play_addr"\s*:\s*\{[^}]*url_list[^]]*\[1?\]\s*:\s*"([^"]+)"',
                            r'"playwm"\s*:\s*"([^"]+)"',
                            r'"play"\s*:\s*"([^"]+)"']:
                    m2 = _re.search(pat, html)
                    if m2:
                        play_url = m2.group(1).replace('playwm', 'play')
                        break

            # 方法 3: 搜索所有 script 标签的 text 内容
            if not play_url:
                try:
                    scripts = driver.find_elements('tag name', 'script')
                    for s in scripts:
                        txt = s.get_attribute('textContent') or ''
                        if 'play_addr' in txt or 'awemeDetail' in txt:
                            for pat in [r'"play_addr"[^}]*url_list[^]]*\[\d+\]\s*:\s*"([^"]+)"']:
                                m3 = _re.search(pat, txt)
                                if m3:
                                    play_url = m3.group(1).replace('playwm', 'play')
                                    break
                            if play_url:
                                break
                except Exception as e:
                    print(f"[SE-Douyin] script 搜索失败: {e}")

            # 更新 cookie
            cookies_after = driver.get_cookies()
            self._write_cookie_jar(cookies_after)

            if not play_url:
                print(f"[SE-Douyin] ❌ 没找到 play_url")
                try:
                    body_text = driver.find_element('tag name', 'body').text[:300]
                    print(f"  页面片段: {body_text}")
                except Exception:
                    pass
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
                'extractor': 'douyin (Selenium)',
            }

            if download:
                self._download(play_url, result, output_dir)

            print(f"[SE-Douyin] ✅ 成功! title={title[:40]}")
            return result

        except Exception as e:
            print(f"[SE-Douyin] ❌ {type(e).__name__}: {str(e)[:200]}")
            try:
                if self._driver:
                    self._driver.quit()
            except Exception:
                pass
            self._driver = None
            return None

    def _download(self, play_url, info, output_dir):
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
_se_douyin: Optional[SeleniumDouyinParser] = None


def get_pw_douyin():
    """兼容旧接口名（返回 Selenium 版本的解析器）"""
    global _se_douyin, _pw_error
    if _se_douyin is None:
        _se_douyin = SeleniumDouyinParser()
    return _se_douyin if _se_douyin.available else None
