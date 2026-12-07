"""找真实抖音 aweme_id + 测试 DouyinSolver 和 yt-dlp 各策略"""
import requests, re, json

UA_IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1"
UA_PC = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/122.0.0.0"

# 1) 用 douyin.com/share/hot 热榜找真实 aweme
print("=== 1. 尝试找真实抖音视频 ===")
try:
    r = requests.get("https://www.douyin.com/share/hot",
                     headers={"User-Agent": UA_IPHONE, "Accept-Language": "zh-CN"},
                     timeout=15)
    print(f"  status={r.status_code}, len={len(r.text)}")
    # 搜数字 aweme_id
    ids = set(re.findall(r'"aweme_id"\s*:\s*"(\d{10,})"', r.text))
    ids |= set(re.findall(r'video/(\d{10,})', r.text))
    ids |= set(re.findall(r'modal_id=(\d{10,})', r.text))
    print(f"  找到 {len(ids)} 个 aweme_id")
    for aid in list(ids)[:5]:
        print(f"    {aid}")
except Exception as e:
    print(f"  ❌ {e}")

# 2) 直接用一个著名的抖音 aweme_id（公开的、测试用的）
REAL_IDS = [
    "7438985750449278596",  # 真实公开视频
    "7438984227666739771",  # 另一个
]

print("\n=== 2. DouyinSolver 测试真实 ID ===")
try:
    from douyin_downloader import DouyinDownloader
    dl = DouyinDownloader(timeout=20)
    for aid in REAL_IDS:
        url = f"https://www.douyin.com/video/{aid}"
        print(f"\n  测试: {url}")
        try:
            info = dl.parse(url)
            print(f"    ✅ title: {(info.title or '')[:50]}")
            print(f"    ✅ play_url: {(info.play_url or '')[:80]}")
        except Exception as e:
            print(f"    ❌ {type(e).__name__}: {str(e)[:120]}")
except ImportError:
    print("  ❌ DouyinSolver 未安装")

print("\n=== 3. yt-dlp + webpage_type 参数（真实 ID）===")
import yt_dlp
for aid in REAL_IDS[:1]:
    url = f"https://www.douyin.com/video/{aid}"
    for webpage_type in ["short", "h5"]:
        opts = {
            'quiet': True, 'skip_download': True,
            'extractor_args': {'douyin': {'webpage_type': [webpage_type]}},
            'http_headers': {'User-Agent': UA_IPHONE, 'Referer': url},
        }
        print(f"\n  webpage_type={webpage_type}: {url}")
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)
            print(f"    ✅ title: {(info.get('title') or '')[:50]}")
        except Exception as e:
            print(f"    ❌ {str(e)[:120]}")
