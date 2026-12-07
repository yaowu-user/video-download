"""干净的端到端测试"""
import requests

API = "http://localhost:8000"

def test(name, url):
    print(f"\n{'='*55}")
    print(f"  {name}")
    print(f"  {url[:70]}")
    print(f"{'='*55}")
    try:
        r = requests.post(f"{API}/api/info", json={"url": url}, timeout=45)
        if r.status_code == 200:
            d = r.json().get('data', {})
            print(f" ✅ title:    {(d.get('title') or '')[:50]}")
            print(f" ✅ duration: {d.get('duration_string')}")
            print(f" ✅ uploader: {d.get('uploader')}")
            print(f" ✅ extractor:{d.get('extractor')}")
            print(f" ✅ formats:  {len(d.get('formats',[]))} 个")
            print(f" ✅ thumbnail:{(d.get('thumbnail') or '')[:50]}...")
        else:
            d = r.json()
            msg = d.get('detail', d)
            lines = str(msg).split('\n')
            print(f" ❌ HTTP {r.status_code}")
            for line in lines[:5]:
                print(f"    {line[:90]}")
    except Exception as e:
        print(f" ❌ {type(e).__name__}: {str(e)[:120]}")

# B站 - 必须成功
test("B站 720P测试", "https://www.bilibili.com/video/BV1GJ411x7h7")
test("B站 另一视频", "https://www.bilibili.com/video/BV1xx411c7mu")

# 抖音
test("抖音 jingxuan 精选弹窗",
     "https://www.douyin.com/jingxuan?modal_id=7616525576125676338")
test("抖音 video 标准页",
     "https://www.douyin.com/video/7616525576125676338")

# YouTube
test("YouTube 公开视频 (可能超时)",
     "https://www.youtube.com/watch?v=dQw4w9WgXcQ")
