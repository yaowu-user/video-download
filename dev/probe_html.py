"""直接 iPhone UA 看抖音视频页 HTML 里到底有啥"""
import requests, re

UA_IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1"
UA_PC = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/122.0.0.0"

aweme_id = "7438985750449278596"

for label, ua, use_cookie in [
    ("iPhone UA 无cookie", UA_IPHONE, False),
    ("PC UA 无cookie", UA_PC, False),
]:
    print(f"\n{'='*60}")
    print(f"{label}")
    print(f"{'='*60}")
    url = f"https://www.douyin.com/video/{aweme_id}"
    try:
        r = requests.get(url, headers={
            "User-Agent": ua,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
        }, timeout=15)
        print(f"  status={r.status_code}, final_url={r.url}")
        html = r.text
        print(f"  HTML size: {len(html)} bytes")

        # 搜各种特征
        for kw in ['__NEXT_DATA__', '_ROUTER_DATA', 'play_addr', 'playwm',
                   'awemeDetail', 'itemStruct', 'videoList',
                   'app-web.js', 'render-data', 'SIGI_STATE']:
            idx = html.find(kw)
            if idx >= 0:
                context = html[max(0, idx-30):idx+150].replace('\n', ' ')
                print(f"  ✅ 含 '{kw}': ...{context}...")
            else:
                print(f"  ❌ 不含 '{kw}'")

        # 看看 script 标签情况
        scripts = re.findall(r'<script[^>]*>', html)
        print(f"  <script> 标签数: {len(scripts)}")
        for s in scripts[:5]:
            print(f"    {s}")

        # 保存到文件方便看
        fname = f"D:/Trae/trae1/video-downloader/douyin_{label.replace(' ','_')}.html"
        with open(fname, 'w', encoding='utf-8') as f:
            f.write(html)
        print(f"  保存到: {fname}")

    except Exception as e:
        print(f"  ❌ {e}")
