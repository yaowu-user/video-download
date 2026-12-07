"""抖音终极解析器 - undetected-chromedriver + fetch aweme API"""
import time, json, re, tempfile, threading
from pathlib import Path
from typing import Dict, Any, Optional

_driver = None
_lock = threading.Lock()
_cookie_file = None


def _get_driver():
    global _driver, _cookie_file
    with _lock:
        if _driver is not None:
            try:
                _driver.title
                return _driver
            except Exception:
                try: _driver.quit()
                except: pass
                _driver = None

        try:
            import undetected_chromedriver as uc
        except ImportError as e:
            print(f"[DY] undetected-chromedriver 未装: {e}")
            return None

        try:
            o = uc.ChromeOptions()
            o.add_argument('--headless=new')
            o.add_argument('--window-size=1920,1080')
            print("[DY] 启动 UC Chrome...")
            _driver = uc.Chrome(options=o, version_main=154)
            print(f"[DY] ✅ Chrome 启动成功")
            return _driver
        except Exception as e:
            print(f"[DY] ❌ Chrome 启动失败: {type(e).__name__}: {str(e)[:150]}")
            return None


def get_cookie_file() -> Optional[str]:
    global _cookie_file
    d = _get_driver()
    if d:
        try:
            cookies = d.get_cookies()
            _cookie_file = _write_cookies(cookies)
        except Exception:
            pass
    return _cookie_file


def _write_cookies(cookies):
    tmp = tempfile.NamedTemporaryFile(mode='w', suffix='_dy.txt', delete=False, encoding='utf-8')
    tmp.write("# Netscape HTTP Cookie File\n")
    for c in cookies:
        dom = c.get('domain', '')
        if not dom: continue
        tmp.write(f"{dom}\t{'TRUE' if dom.startswith('.') else 'FALSE'}\t"
                  f"{c.get('path','/')}\t{'TRUE' if c.get('secure') else 'FALSE'}\t"
                  f"{int(c.get('expiry',0) or 0)}\t{c['name']}\t{c['value']}\n")
    tmp.close()
    return tmp.name


def parse(url: str, download: bool = False,
          output_dir: Path = Path("downloads")) -> Optional[Dict[str, Any]]:
    """解析抖音视频（零 Cookie 终极方案）"""
    m = re.search(r'/video/(\d+)', url)
    if not m:
        m = re.search(r'(\d{15,})', url)
    if not m:
        return None
    aweme_id = m.group(1)
    clean_url = f"https://www.douyin.com/video/{aweme_id}"

    d = _get_driver()
    if d is None:
        return None

    try:
        print(f"[DY] 访问: {clean_url}")

        # ====== 关键：先预热 cookie（访问首页/热榜拿完整 cookie）======
        # 如果不预热，抖音只给我们部分 cookie，fetch aweme API 会返回 {}
        for warm_url in ["https://www.douyin.com/", "https://www.douyin.com/hot"]:
            try:
                d.get(warm_url)
                time.sleep(2)
            except Exception:
                pass

        # 再访问目标视频页
        d.get(clean_url)
        time.sleep(4)

        # 检查是否被重定向（重定向说明视频不存在/已删除）
        cur = d.current_url
        if aweme_id not in cur or 'jingxuan' in cur:
            print(f"[DY] ⚠️ URL 被重定向到 {cur}，视频可能不存在")
            # 但还是试试 fetch（有时重定向后 cookie 依然可用）

        # ====== 核心方案：浏览器 fetch aweme API ======
        print(f"[DY] fetch aweme API...")
        play_url = None
        title = ""
        duration = 0
        uploader = ""
        cover = ""

        try:
            result = d.execute_async_script(f"""
                var done = arguments[0];
                fetch('/aweme/v1/web/aweme/detail/?aweme_id={aweme_id}&aid=6383&channel=channel_pc_web')
                    .then(r => r.text())
                    .then(t => {{ try {{ done(JSON.parse(t)); }} catch(e) {{ done({{}}); }} }})
                    .catch(e => done({{}}));
            """)
            if result and isinstance(result, dict) and result.get('aweme_detail'):
                a = result['aweme_detail']
                title = a.get('desc', '')
                duration_ms = a.get('duration', 0)
                duration = duration_ms / 1000 if duration_ms else 0
                author = a.get('author', {})
                uploader = author.get('nickname', '') if isinstance(author, dict) else ''
                v = a.get('video', {})
                play_list = v.get('play_addr', {}).get('url_list', [])
                if play_list:
                    # 第一个通常是带水印的，找无水印的
                    for pu in play_list:
                        if 'douyinvod.com' in pu or 'tos-cn-ve' in pu:
                            play_url = pu
                            break
                    if not play_url:
                        play_url = play_list[0]
                    # 确保 play（非 playwm）
                    play_url = play_url.replace('playwm', 'play')
                cover_list = v.get('cover', {}).get('url_list', [])
                cover = cover_list[0] if cover_list else ''
                print(f"[DY] ✅ fetch 成功! title={title[:40]}, play={'✅' if play_url else '❌'}")
            else:
                print(f"[DY] fetch 返回异常数据: {str(result)[:150]}")
        except Exception as e:
            print(f"[DY] fetch 异常: {type(e).__name__}: {str(e)[:100]}")

        # ====== 备用方案: HTML script 里搜 ======
        if not play_url:
            html = d.page_source
            for pat in [r'https://[^"\']+douyinvod[^"\']+\.mp4[^"\']*',
                        r'https://[^"\']+tos-cn[^"\']+\.mp4[^"\']*',
                        r'https://[^"\']+douyinpic[^"\']+\.mp4[^"\']*']:
                m2 = re.search(pat, html)
                if m2:
                    play_url = m2.group(0).replace('playwm', 'play')
                    print(f"[DY] ✅ HTML 正则抓到: {play_url[:80]}")
                    break

        # 更新 cookie
        cookies = d.get_cookies()
        _cookie_file = _write_cookies(cookies)

        if not play_url:
            print(f"[DY] ❌ 没能拿到 play_url")
            return None

        result = {
            'aweme_id': aweme_id,
            'title': title,
            'duration': duration,
            'duration_string': _fmt_dur(duration),
            'uploader': uploader,
            'thumbnail': cover,
            'play_url': play_url,
            'webpage_url': clean_url,
            'extractor': 'douyin (UC)',
        }

        if download:
            _download(play_url, result, output_dir)

        print(f"[DY] ✅ 最终成功! title={title[:40]}, play_url={play_url[:80]}...")
        return result

    except Exception as e:
        print(f"[DY] ❌ 异常: {type(e).__name__}: {str(e)[:200]}")
        try:
            if _driver: _driver.quit()
        except: pass
        globals()['_driver'] = None
        return None


def _download(play_url, info, output_dir):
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


def _fmt_dur(seconds):
    if not seconds: return ""
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"
