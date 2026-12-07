"""最终端到端验证 - 用真实 aweme"""
import requests, time, sys

API = "http://localhost:8000"
REAL_DOUYIN = "https://www.douyin.com/video/7689786168489402553"  # 真实 aweme
REAL_DOUYIN2 = "https://www.douyin.com/video/7690209393870721871"  # 另一个真实 aweme

def test(name, url, timeout=120):
    print(f"\n{'='*60}")
    print(f"  {name}")
    print(f"  {url[:70]}")
    print(f"{'='*60}")
    t0 = time.time()
    try:
        r = requests.post(f"{API}/api/info", json={"url": url}, timeout=timeout)
        elapsed = time.time() - t0
        if r.status_code == 200:
            d = r.json().get('data', {})
            title = (d.get('title') or '')[:50]
            pu = d.get('_douyin_play_url', '')[:80]
            print(f" ✅ 成功! ({elapsed:.1f}s)")
            print(f"    title:    {title}")
            print(f"    duration: {d.get('duration_string')}")
            print(f"    uploader: {d.get('uploader')}")
            print(f"    extractor:{d.get('extractor')}")
            if pu:
                print(f"    play_url: ✅ 有直链!")
        else:
            msg = str(r.json().get('detail', r.json()))
            print(f" ❌ HTTP {r.status_code} ({elapsed:.1f}s)")
            for line in msg.split('\n')[:5]:
                print(f"    {line[:90]}")
    except requests.Timeout:
        print(f" ❌ 超时 (> {timeout}s)")
    except Exception as e:
        print(f" ❌ {type(e).__name__}: {str(e)[:100]}")

# 1. B站（回归）
test("B站", "https://www.bilibili.com/video/BV1GJ411x7h7")

# 2. 抖音真实 aweme
test("抖音真实视频 1", REAL_DOUYIN)

# 3. 抖音真实 aweme 2
test("抖音真实视频 2", REAL_DOUYIN2)
