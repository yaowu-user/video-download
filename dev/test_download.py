"""完整端到端：解析 + 下载"""
import requests, time, sys, os

API = "http://localhost:8000"

url = "https://www.douyin.com/video/7689786168489402553"

print(f"{'='*60}")
print(f"完整下载流程测试")
print(f"URL: {url}")
print(f"{'='*60}")

# Step 1: 解析
print("\n[1] 解析视频信息...")
r = requests.post(f"{API}/api/info", json={"url": url}, timeout=120)
assert r.status_code == 200, f"解析失败: {r.text}"
info = r.json()['data']
print(f"    ✅ title: {info['title'][:50]}")
print(f"    ✅ 有直链: {'_douyin_play_url' in info and bool(info.get('_douyin_play_url'))}")

# Step 2: 开始下载
print("\n[2] 创建下载任务...")
r = requests.post(f"{API}/api/download", json={"url": url, "quality": "best"}, timeout=10)
assert r.status_code == 200, f"创建下载失败: {r.text}"
task_id = r.json()['data']['task_id']
print(f"    ✅ task_id: {task_id}")

# Step 3: 轮询状态
print("\n[3] 轮询下载状态...")
for i in range(60):
    time.sleep(2)
    r = requests.get(f"{API}/api/status/{task_id}")
    data = r.json()
    status = data['status']
    progress = data.get('progress', 0)
    title = data.get('title', '')
    print(f"    [{i*2:3d}s] status={status} progress={progress:.1f}% title={title[:30]}")
    if status in ('done', 'failed', 'cancelled'):
        break

if status == 'done':
    print(f"\n🎉🎉🎉 下载完成！")
    print(f"    filename: {data.get('filename')}")
    print(f"    filepath: {data.get('filepath')}")
    if data.get('filepath') and os.path.exists(data['filepath']):
        size_mb = os.path.getsize(data['filepath']) / 1024 / 1024
        print(f"    size: {size_mb:.2f} MB")
        print(f"    ✅ 文件真实存在！")
    else:
        print(f"    ❌ 文件不存在")
else:
    print(f"\n❌ 下载失败: {data.get('error')}")
