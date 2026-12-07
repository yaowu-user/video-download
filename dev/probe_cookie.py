"""并行验证：browser-cookie3 + playwright"""
import subprocess, sys, time

# 1. browser-cookie3
print("=" * 60)
print("方案 A: browser-cookie3 读抖音 cookie")
print("=" * 60)
try:
    import browser_cookie3
    for name, loader in [
        ("Chrome", browser_cookie3.chrome),
        ("Edge", browser_cookie3.edge),
    ]:
        try:
            cj = loader(domain_name='.douyin.com')
            cookies = list(cj)
            if cookies:
                print(f"  ✅ {name}: 拿到 {len(cookies)} 个 cookie")
                for c in cookies[:5]:
                    print(f"     {c.name}={str(c.value)[:30]}...")
            else:
                print(f"  ⚠️  {name}: 0 个 cookie")
        except Exception as e:
            print(f"  ❌ {name}: {type(e).__name__}: {str(e)[:80]}")
except Exception as e:
    print(f"❌ browser-cookie3 不可用: {e}")

# 2. 试试直接用 cookie dict + requests 请求抖音
print("\n" + "=" * 60)
print("方案 A-2: browser-cookie3 拿 cookie → requests 调 aweme API")
print("=" * 60)
try:
    import requests
    cj = browser_cookie3.chrome(domain_name='.douyin.com')
    cookies_dict = {c.name: c.value for c in cj}
    if cookies_dict:
        aweme_id = "7616525576125676338"
        url = f"https://www.douyin.com/aweme/v1/web/aweme/detail/?aweme_id={aweme_id}&aid=6383&channel=channel_pc_web"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            "Referer": f"https://www.douyin.com/video/{aweme_id}",
        }
        r = requests.get(url, headers=headers, cookies=cookies_dict, timeout=15)
        print(f"  status={r.status_code}, len={len(r.text)}")
        if r.status_code == 200 and len(r.text) > 50:
            import json
            d = r.json()
            print(f"  ✅ 成功! aweme_detail keys: {list(d.get('aweme_detail', {}).keys())[:15]}")
        else:
            print(f"  raw[:300]: {r.text[:300]}")
    else:
        print("  ⚠️  没 cookie，跳过")
except Exception as e:
    print(f"  ❌ {e}")

# 3. 最终：给 yt-dlp 喂 cookie jar
print("\n" + "=" * 60)
print("方案 A-3: browser-cookie3 拿 cookie → 写 cookies.txt → yt-dlp 用")
print("=" * 60)
try:
    import tempfile, os
    cj = browser_cookie3.chrome(domain_name='.douyin.com')
    cookies = list(cj)
    if cookies:
        # 写成 Netscape 格式 cookie.txt
        tmp = tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8')
        tmp.write("# Netscape HTTP Cookie File\n")
        for c in cookies:
            flag = "TRUE" if c.domain.startswith(".") else "FALSE"
            path = c.path or "/"
            secure = "TRUE" if c.secure else "FALSE"
            expires = int(c.expires) if c.expires else 0
            tmp.write(f".douyin.com\t{flag}\t{path}\t{secure}\t{expires}\t{c.name}\t{c.value}\n")
        tmp.close()
        cookie_path = tmp.name
        print(f"  ✅ 写入 cookie.txt: {cookie_path} ({len(cookies)} cookies)")

        # 让 yt-dlp 用
        import yt_dlp
        aweme_id = "7616525576125676338"
        opts = {
            'quiet': True, 'skip_download': True,
            'cookiefile': cookie_path,
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Referer': f'https://www.douyin.com/video/{aweme_id}',
            }
        }
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(f"https://www.douyin.com/video/{aweme_id}", download=False)
        print(f"  ✅ yt-dlp 成功! title={info.get('title','?')[:60]}")
        print(f"     可用格式数: {len(info.get('formats', []))}")
        os.unlink(cookie_path)
    else:
        print("  ⚠️  无 cookie")
except Exception as e:
    print(f"  ❌ {type(e).__name__}: {str(e)[:200]}")
