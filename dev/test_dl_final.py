import requests, time, sys, os

API = "http://localhost:8000"
url = "https://www.douyin.com/video/7689786168489402553"

print(f"=== 完整下载测试 ===\nURL: {url}")

# 解析
r = requests.post(f"{API}/api/info", json={"url": url}, timeout=120)
info = r.json()['data']
print(f"\n✅ 解析成功: {info['title'][:40]}")
print(f"   extractor: {info.get('extractor')}")
print(f"   有直链: {bool(info.get('_douyin_play_url'))}")

# 下载
r = requests.post(f"{API}/api/download", json={"url": url, "quality": "best"}, timeout=10)
task_id = r.json()['data']['task_id']
print(f"\n✅ 下载任务: {task_id}")

# 轮询
print(f"\n{'time':>6s}  {'status':<12s}  {'progress':>8s}  title")
print("-" * 70)
final = None
for i in range(60):
    time.sleep(2)
    r = requests.get(f"{API}/api/status/{task_id}")
    data = r.json().get('data', {})
    st = data.get('status', '?')
    pg = data.get('progress', 0) or 0
    tt = (data.get('title') or '')[:25]
    print(f"{i*2:>5d}s  {st:<12s}  {pg:>7.1f}%  {tt}")
    final = data
    if st in ('done', 'failed', 'cancelled'):
        break

if final and final.get('status') == 'done':
    fp = final.get('filepath', '')
    fn = final.get('filename', '')
    print(f"\n{'='*60}")
    print(f"🎉🎉🎉 下载成功！")
    print(f"   文件名: {fn}")
    print(f"   路径: {fp}")
    if fp and os.path.exists(fp):
        size_mb = os.path.getsize(fp) / 1024 / 1024
        print(f"   大小: {size_mb:.2f} MB ✅")
    else:
        print(f"   ❌ 文件不存在")
else:
    err = final.get('error') if final else 'no response'
    print(f"\n❌ 失败: {err}")
