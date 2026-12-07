"""完整下载流程 v2 - 修正 API 响应结构"""
import requests, time, sys, os

API = "http://localhost:8000"
url = "https://www.douyin.com/video/7689786168489402553"

print(f"解析: {url}")
r = requests.post(f"{API}/api/info", json={"url": url}, timeout=120)
assert r.status_code == 200
info = r.json()['data']
print(f"  title: {info['title'][:40]}")
print(f"  直链: {bool(info.get('_douyin_play_url'))}")

print(f"\n创建下载任务...")
r = requests.post(f"{API}/api/download", json={"url": url, "quality": "best"}, timeout=10)
assert r.status_code == 200
task_id = r.json()['data']['task_id']
print(f"  task_id: {task_id}")

print(f"\n轮询状态...")
for i in range(60):
    time.sleep(2)
    r = requests.get(f"{API}/api/status/{task_id}")
    j = r.json()
    data = j.get('data', j)
    status = data.get('status', 'unknown')
    progress = data.get('progress', 0)
    title = data.get('title', '')
    print(f"  [{i*2:3d}s] {status} {progress:.1f}% {title[:25]}")
    if status in ('done', 'failed', 'cancelled'):
        break

if status == 'done':
    fp = data.get('filepath', '')
    print(f"\n🎉 完成！")
    print(f"  file: {data.get('filename')}")
    if fp and os.path.exists(fp):
        print(f"  size: {os.path.getsize(fp)/1024/1024:.2f} MB ✅")
    else:
        print(f"  ❌ 文件不存在: {fp}")
else:
    print(f"\n❌ 失败: {data.get('error')}")
