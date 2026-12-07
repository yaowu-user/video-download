import sys; sys.path.insert(0, 'backend')
from douyin_final import parse
import time

# 真实的 aweme（从抖音热榜抓的）
urls = [
    "https://www.douyin.com/video/7689786168489402553",
    "https://www.douyin.com/video/7690209393870721871",
]

for url in urls:
    print(f"\n{'='*60}")
    print(f"测试: {url}")
    print(f"{'='*60}")
    t0 = time.time()
    r = parse(url)
    elapsed = time.time() - t0
    if r:
        title = r.get('title', '')[:50]
        pu = r.get('play_url', '')[:120]
        print(f'✅ 成功 ({elapsed:.1f}s)')
        print(f'   title: {title}')
        print(f'   uploader: {r.get("uploader")}')
        print(f'   duration: {r.get("duration_string")}')
        print(f'   play_url: {pu}')
    else:
        print(f'❌ 失败 ({elapsed:.1f}s)')
