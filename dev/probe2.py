"""继续探测抖音分享页 + 经典 aweme/iteminfo 接口"""
import re, json, requests

UA_PC = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
UA_IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1"

aweme_id = "7616525576125676338"

# 1) 经典 web/api/v2/aweme/iteminfo
print("=== 1) iesdouyin web/api/v2/aweme/iteminfo ===")
try:
    url1 = f"https://www.iesdouyin.com/web/api/v2/aweme/iteminfo/?item_ids={aweme_id}"
    r = requests.get(url1, headers={"User-Agent": UA_IPHONE}, timeout=15)
    print(f"  status={r.status_code}, len={len(r.text)}")
    if r.status_code == 200:
        try:
            data = r.json()
            print(f"  keys={list(data.keys())}")
            item = data.get("item_list", [{}])[0] if data.get("item_list") else {}
            print(f"  aweme_id={item.get('aweme_id')}, title={(item.get('desc') or '')[:50]}")
            v = item.get("video", {})
            play_addr = v.get("play_addr", {}).get("url_list", [])
            print(f"  play_addr.url_list[:2]={play_addr[:2]}")
        except:
            print(f"  raw[:200]={r.text[:200]}")
except Exception as e:
    print(f"  ❌ {e}")

# 2) v.douyin.com 短链（先找个真实的）
print("\n=== 2) 搜索真实 v.douyin.com 短链（通过抖音热榜 API） ===")
# 用 creator.douyin.com 热榜试试能不能拿到真实 aweme_id
try:
    url2 = "https://creator.douyin.com/aweme/v1/creator/data/billboard/?billboard_type=4"
    r = requests.get(url2, headers={
        "User-Agent": UA_PC,
        "Referer": "https://creator.douyin.com/billboard/hot_aweme",
    }, timeout=15)
    print(f"  status={r.status_code}")
    if r.status_code == 200:
        d = r.json()
        print(f"  热榜条目数: {len(d.get('data', {}).get('billboard_data', []))}")
        for item in d.get("data", {}).get("billboard_data", [])[:3]:
            print(f"    - {item.get('title', '')[:40]} | link={item.get('link', '')[:80]}")
except Exception as e:
    print(f"  ❌ {e}")

# 3) 直接搜索抖音开放数据（aweme/v1/web/aweme/detail） - 无签名版（可能被封）
print("\n=== 3) aweme/v1/web/aweme/detail ===")
try:
    url3 = f"https://www.douyin.com/aweme/v1/web/aweme/detail/?aweme_id={aweme_id}&aid=6383&channel=channel_pc_web"
    r = requests.get(url3, headers={"User-Agent": UA_PC, "Referer": f"https://www.douyin.com/video/{aweme_id}"}, timeout=15)
    print(f"  status={r.status_code}, len={len(r.text)}")
    print(f"  raw[:300]={r.text[:300]}")
except Exception as e:
    print(f"  ❌ {e}")
