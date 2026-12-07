import requests, time
API = "http://127.0.0.1:8001"

# B站
print("=== B站 ===")
r = requests.post(f"{API}/api/info", json={"url": "https://www.bilibili.com/video/BV1GJ411x7h7"}, timeout=60)
print(f"  HTTP {r.status_code}")
if r.status_code == 200:
    d = r.json()['data']
    print(f"  ✅ title: {(d.get('title') or '')[:50]}")

# 抖音真实视频
for aid in ["7689786168489402553", "7690209393870721871"]:
    url = f"https://www.douyin.com/video/{aid}"
    print(f"\n=== 抖音 {aid} ===")
    t0 = time.time()
    r = requests.post(f"{API}/api/info", json={"url": url}, timeout=180)
    elapsed = time.time() - t0
    print(f"  HTTP {r.status_code} ({elapsed:.1f}s)")
    if r.status_code == 200:
        d = r.json()['data']
        print(f"  ✅ title: {(d.get('title') or '')[:50]}")
        print(f"  ✅ extractor: {d.get('extractor')}")
        pu = d.get('_douyin_play_url', '')
        print(f"  ✅ 直链: {'有' if pu else '无'} ({pu[:80] if pu else ''})")
    else:
        msg = str(r.json().get('detail', ''))[:200]
        print(f"  ❌ {msg}")
