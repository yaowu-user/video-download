import sys; sys.path.insert(0, 'backend')
from douyin_final import parse
import time

url = 'https://www.douyin.com/video/7438985750449278596'
print(f'=== CDP版测试: {url} ===')
t0 = time.time()
r = parse(url)
elapsed = time.time() - t0
if r:
    print(f'✅ 成功 ({elapsed:.1f}s)')
    t = r.get('title', '')[:50]
    p = r.get('play_url', '')[:120]
    print(f'   title: {t}')
    print(f'   play_url: {p}')
else:
    print(f'❌ 失败 ({elapsed:.1f}s)')
