"""Playwright 头less 方案可行性验证"""
import time, sys

# 1) 检查 playwright
try:
    from playwright.sync_api import sync_playwright
    print("✅ playwright 已安装")
except ImportError:
    print("❌ playwright 未安装")
    sys.exit(1)

# 2) 检查 chromium 是否已装
import subprocess
result = subprocess.run(['python', '-m', 'playwright', 'install', '--dry-run', 'chromium'],
                       capture_output=True, text=True, timeout=30)
print(f"Chromium dry-run: {result.returncode}")

# 3) 实测：用 playwright 完整流程访问抖音
start = time.time()
URL = "https://www.douyin.com/video/7438985750449278596"
print(f"\n=== 实测 playwright 访问: {URL} ===")

with sync_playwright() as p:
    try:
        browser = p.chromium.launch(headless=True)
    except Exception as e:
        print(f"❌ Chromium 未安装: {e}")
        # 尝试安装
        print("正在安装 Chromium...")
        subprocess.run([sys.executable, '-m', 'playwright', 'install', 'chromium'],
                      capture_output=True, timeout=300)
        browser = p.chromium.launch(headless=True)

    ctx = browser.new_context(
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1",
        viewport={"width": 390, "height": 844},
        locale="zh-CN",
    )
    page = ctx.new_page()

    # 先访问首页预热 cookie
    print("  [1] 访问 douyin.com 首页预热...")
    page.goto("https://www.douyin.com/", wait_until="domcontentloaded", timeout=30000)
    time.sleep(1.5)
    initial_cookies = ctx.cookies()
    print(f"      初始 cookies: {len(initial_cookies)} 个")
    for c in initial_cookies[:5]:
        print(f"      . {c['name']}={c['value'][:25]}...")

    # 访问视频页
    print(f"  [2] 访问视频页...")
    page.goto(URL, wait_until="domcontentloaded", timeout=30000)
    time.sleep(4)  # 等 JS 渲染

    # 拿 SSR 数据
    next_data = page.evaluate("() => document.getElementById('__NEXT_DATA__')?.textContent")
    router_data = page.evaluate("() => typeof window._ROUTER_DATA === 'object' && Object.keys(window._ROUTER_DATA).length > 0")
    cookies_after = ctx.cookies()
    print(f"      视频页 cookies: {len(cookies_after)} 个")
    print(f"      __NEXT_DATA__: {'✅' if next_data else '❌'} ({len(next_data or '')} chars)")
    print(f"      _ROUTER_DATA:  {'✅' if router_data else '❌'}")

    # 解析 __NEXT_DATA__ 拿视频信息
    if next_data:
        import json
        try:
            data = json.loads(next_data)
            pp = data.get('props', {}).get('pageProps', {})
            print(f"      pageProps keys: {list(pp.keys())[:10]}")

            # awemeDetail
            detail = pp.get('awemeDetail') or pp.get('itemInfo', {}).get('itemStruct')
            if detail:
                print(f"      ✅ 标题: {detail.get('desc', '')[:60]}")
                vid = detail.get('video', {})
                play = vid.get('play_addr', {}).get('url_list', [])
                if play:
                    print(f"      ✅ 无水印直链: {play[0][:100]}...")
                else:
                    print(f"      ❌ 没有 play_addr")
                    # 搜整个 JSON 里的 url_list
                    s = json.dumps(data)
                    idx = s.find('play_addr')
                    if idx >= 0:
                        print(f"      ... 在 JSON 中找到 play_addr 上下文: {s[idx:idx+200]}")

            # 保存 playwright cookie jar 给 yt-dlp 用
            import tempfile
            tmp = tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8')
            tmp.write("# Netscape HTTP Cookie File\n# playwright-generated\n")
            for c in cookies_after:
                flag = "TRUE" if c['domain'].startswith('.') else "FALSE"
                expires = int(c.get('expires', 0)) if c.get('expires') and c['expires'] > 0 else 0
                tmp.write(f"{c['domain']}\t{flag}\t{c['path'] or '/'}\t{'TRUE' if c.get('secure') else 'FALSE'}\t{expires}\t{c['name']}\t{c['value']}\n")
            tmp.close()
            print(f"\n  [3] Playwright cookie jar → {tmp.name}")
            print(f"      cookie 数量: {len(cookies_after)}")

        except Exception as e:
            print(f"      JSON 解析失败: {e}")
    else:
        # 直接从页面 HTML 搜 play_addr 相关关键词
        html = page.content()
        for kw in ['play_addr', 'playwm', 'play_url', 'awemeDetail']:
            cnt = html.count(kw)
            if cnt:
                print(f"      HTML 含 '{kw}': {cnt} 次")
        # 截取中间部分
        idx = html.find('play_addr')
        if idx >= 0:
            print(f"      上下文: ...{html[max(0,idx-50):idx+200]}...")

    browser.close()

print(f"\n⏱️ 耗时: {time.time() - start:.1f}s")
