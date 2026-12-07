"""自己写抖音解析器 - 探测抖音视频页的当前 HTML 结构"""
import re, json, requests

# iPhone UA 绕过桌面端反爬
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1"
HEADERS = {
    "User-Agent": UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9",
}

# 先找个真实视频试试
for test in [
    ("video URL", "https://www.douyin.com/video/7616525576125676338"),
]:
    label, url = test
    print(f"\n=== [{label}] {url} ===")
    try:
        r = requests.get(url, headers=HEADERS, timeout=20, allow_redirects=True)
        print(f"  status={r.status_code}, final_url={r.url}")
        print(f"  content-length={len(r.text)}")

        html = r.text

        # 1) 搜索 _ROUTER_DATA (DouyinSolver 用的)
        for pat in [r"window\._ROUTER_DATA\s*=\s*(\{.*?\})</script>",
                    r"window\._ROUTER_DATA\s*=\s*(\{.*?\})\s*;?\s*</",
                    r"_ROUTER_DATA.*?(\{.*?\})"]:
            m = re.search(pat, html, re.DOTALL)
            if m:
                print(f"  ✅ 找到 _ROUTER_DATA ({len(m.group(1))} chars), 前100: {m.group(1)[:100]}")
                break
        else:
            print("  ❌ 没找到 _ROUTER_DATA")

        # 2) __NEXT_DATA__ (抖音用 Next.js)
        m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.DOTALL)
        if m:
            print(f"  ✅ 找到 __NEXT_DATA__ ({len(m.group(1))} chars)")
            try:
                data = json.loads(m.group(1))
                # 搜 play_addr / play_url
                s = json.dumps(data)
                for key in ['play_addr', 'play_addr_lowbr', 'play_url', 'playwm', 'awemeId', 'aweme_id', 'itemInfo', 'item_list']:
                    cnt = s.count(key)
                    if cnt > 0:
                        print(f"     出现 {cnt} 次 '{key}'")
                # 打印结构前几层
                if 'props' in data and 'pageProps' in data.get('props', {}):
                    pp = data['props']['pageProps']
                    print(f"     pageProps keys: {list(pp.keys())[:15]}")
                    if 'awemeDetail' in pp:
                        aweme = pp['awemeDetail']
                        print(f"     awemeDetail keys: {list(aweme.keys())[:20]}")
                        if 'video' in aweme:
                            v = aweme['video']
                            print(f"     video.play_addr.url_list: {v.get('play_addr', {}).get('url_list', ['N/A'])[:2]}")
                            print(f"     video.play_addr_lowbr.url_list: {v.get('play_addr_lowbr', {}).get('url_list', ['N/A'])[:2]}")
            except Exception as e:
                print(f"     JSON 解析失败: {e}")
        else:
            print("  ❌ 没找到 __NEXT_DATA__")

        # 3) 搜索 playwm / play 关键词
        for kw in ['playwm', '"play"', '"play_addr"']:
            if kw in html:
                print(f"  ✅ 页面含关键词: '{kw}'")
    except Exception as e:
        print(f"  ❌ 请求失败: {e}")
