"""直接测试 douyin_final.parse() - 绕过 API 层"""
import sys, time
sys.path.insert(0, 'backend')
from douyin_final import parse, get_cookie_file

URLS = [
    "https://www.douyin.com/video/7438985750449278596",
    "https://www.douyin.com/jingxuan?modal_id=7616525576125676338",
]

for url in URLS:
    print(f"\n{'='*60}")
    print(f"测试: {url}")
    print(f"{'='*60}")
    t0 = time.time()
    try:
        result = parse(url)
        elapsed = time.time() - t0
        if result:
            print(f"✅ 成功! ({elapsed:.1f}s)")
            print(f"   title: {result.get('title','')[:50]}")
            print(f"   duration: {result.get('duration_string')}")
            print(f"   uploader: {result.get('uploader')}")
            print(f"   play_url: {result.get('play_url','')[:100]}...")
        else:
            print(f"❌ 返回 None ({elapsed:.1f}s)")
    except Exception as e:
        elapsed = time.time() - t0
        print(f"❌ 异常 ({elapsed:.1f}s): {type(e).__name__}: {str(e)[:200]}")

print(f"\ncookie file: {get_cookie_file()}")
