"""端到端验证：B站不崩 + 抖音归一化 + 友好错误"""
import requests, json

API = "http://localhost:8000"

def test(name, url):
    print(f"\n{'='*60}")
    print(f"测试: {name}")
    print(f"URL: {url}")
    try:
        r = requests.post(f"{API}/api/info", json={"url": url}, timeout=30)
        print(f"HTTP {r.status_code}")
        d = r.json()
        if r.status_code == 200:
            print(f"  ✅ title: {(d.get('title') or '')[:60]}")
            print(f"  ✅ duration: {d.get('duration_string')}")
            print(f"  ✅ uploader: {d.get('uploader')}")
            print(f"  ✅ extractor: {d.get('extractor')}")
            print(f"  ✅ formats: {len(d.get('formats', []))} 个")
        else:
            print(f"  ❌ {d.get('detail', d)}")
    except Exception as e:
        print(f"  ❌ 异常: {e}")

# 1) B站（回归测试）
test("B站 BV1GJ411x7h7", "https://www.bilibili.com/video/BV1GJ411x7h7")

# 2) 抖音 jingxuan URL（归一化测试）
test("抖音 jingxuan 精选弹窗",
     "https://www.douyin.com/jingxuan?modal_id=7616525576125676338")

# 3) 抖音标准 video URL
test("抖音 video 标准页",
     "https://www.douyin.com/video/7616525576125676338")

# 4) YouTube（公开视频应该无 cookie 也能用）
test("YouTube 公开视频",
     "https://www.youtube.com/watch?v=dQw4w9WgXcQ")
