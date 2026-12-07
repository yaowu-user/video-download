import requests, time, os
API = "http://127.0.0.1:8001"
url = "https://www.douyin.com/video/7689786168489402553"

print(f"=== 完整下载流程 ===\nURL: {url}")

# 1. 解析
r = requests.post(f"{API}/api/info", json={"url": url}, timeout=120)
assert r.status_code == 200, r.text
info = r.json()['data']
print(f"\n✅ 解析成功")
print(f"   title: {info['title'][:40]}")
print(f"   extractor: {info['extractor']}")

# 2. 下载
r = requests.post(f"{API}/api/download", json={"url": url, "quality": "best"}, timeout=10)
assert r.status_code == 200, r.text
task_id = r.json()['data']['task_id']
print(f"\n✅ 下载任务: {task_id}")

# 3. 轮询
print(f"\n{'time':>5s}  {'status':<12s}  {'progress':>8s}")
print("-" * 30)
final = None
for i in range(60):
    time.sleep(2)
    r = requests.get(f"{API}/api/status/{task_id}")
    data = r.json().get('data', {})
    st = data.get('status', '?')
    pg = data.get('progress', 0) or 0
    print(f"{i*2:>4d}s  {st:<12s}  {pg:>7.1f}%")
    final = data
    if st in ('done', 'failed', 'cancelled'):
        break

if final and final.get('status') == 'done':
    fn = final.get('filename', '')
    fp = final.get('filepath', '')
    print(f"\n🎉 下载完成!")
    print(f"   filename: {fn}")
    print(f"   filepath: {fp}")
    if fp and os.path.exists(fp):
        print(f"   size: {os.path.getsize(fp)/1024/1024:.2f} MB ✅")
    else:
        print(f"   ❌ 文件不存在")
        # 查 downloads 目录
        dl = "D:/Trae/trae1/video-downloader/backend/downloads"
        for f in os.listdir(dl):
            if fn[:20] in f or 'mp4' in f:
                full = os.path.join(dl, f)
                print(f"   找到: {f} ({os.path.getsize(full)/1024/1024:.2f} MB)")
else:
    print(f"\n❌ 失败: {final.get('error') if final else 'no response'}")
