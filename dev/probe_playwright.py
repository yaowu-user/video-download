"""方案验证：用 playwright 头less 浏览器访问抖音视频页拿 SSR 数据"""
import time

# 先看 playwright 是否已装
try:
    from playwright.sync_api import sync_playwright
    print("playwright 已安装")
except ImportError:
    print("playwright 未安装，先 pip install playwright && playwright install chromium")
    exit(1)

aweme_id = "7616525576125676338"
url = f"https://www.douyin.com/video/{aweme_id}"

print(f"\n=== playwright 访问: {url} ===")
start = time.time()

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    # 关键：使用 iPhone UA + 移动视口
    context = browser.new_context(
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1",
        viewport={"width": 390, "height": 844},
        locale="zh-CN",
    )
    page = context.new_page()

    # 先访问首页让抖音给我们一些 cookie
    print("  1) 访问 douyin.com 首页拿初始 cookie...")
    page.goto("httpswww.douyin.com/", wait_until="domcontentloaded", timeout=30000)
    time.sleep(1)
    cookies = context.cookies()
    print(f"     拿到 {len(cookies)} 个 cookie")

    # 再访问视频页
    print(f"  2) 访问视频页...")
    page.goto(url, wait_until="domcontentloaded", timeout=30000)
    time.sleep(3)  # 等 JS 执行完

    # 搜 __NEXT_DATA__ 或 window._ROUTER_DATA
    html = page.content()
    print(f"     HTML len={len(html)}")

    # 拿 SSR 数据
    next_data = page.evaluate("() => document.getElementById('__NEXT_DATA__')?.textContent")
    router_data = page.evaluate("() => JSON.stringify(window._ROUTER_DATA || null)")
    print(f"     __NEXT_DATA__: {'✅ 有' if next_data else '❌ 无'} ({len(next_data or '')} chars)")
    print(f"     _ROUTER_DATA:  {'✅ 有' if router_data and len(router_data) > 5 else '❌ 无'} ({len(router_data or '')} chars)")

    # 试试直接抓 aweme 数据接口
    # 先看看页面里有没有 SSR 注入的
    if next_data:
        import json
        try:
            data = json.loads(next_data)
            pp = data.get('props', {}).get('pageProps', {})
            if 'awemeDetail' in pp:
                aweme = pp['awemeDetail']
                print(f"\n  ✅ 从 __NEXT_DATA__ 拿到 awemeDetail!")
                print(f"     标题: {aweme.get('desc', '')[:60]}")
                v = aweme.get('video', {})
                play = v.get('play_addr', {}).get('url_list', [])
                print(f"     无水印 URL (play): {play[0][:100] if play else 'N/A'}...")
                cover = aweme.get('video', {}).get('cover', {}).get('url_list', [])
                print(f"     封面: {cover[0] if cover else 'N/A'}")
            elif 'itemInfo' in pp:
                info = pp['itemInfo'].get('itemStruct', {})
                print(f"\n  ✅ 从 itemInfo 拿到数据!")
                print(f"     标题: {info.get('desc', '')[:60]}")
            else:
                print(f"\n  pageProps 顶层 keys: {list(pp.keys())[:10]}")
        except Exception as e:
            print(f"  JSON 解析失败: {e}")

    browser.close()

print(f"\n耗时: {time.time() - start:.1f}s")
