import undetected_chromedriver as uc
import time, re, json

o = uc.ChromeOptions()
o.add_argument('--headless=new')

d = uc.Chrome(options=o, version_main=154)
real_id = '7689786168489402553'
url = f'https://www.douyin.com/video/{real_id}'
print(f'访问: {url}')
d.get(url)
time.sleep(5)
print(f'当前 URL: {d.current_url}')

# 方案 1: 让浏览器 fetch aweme API
print('\n=== 方案 1: JS fetch aweme API ===')
try:
    result = d.execute_async_script("""
        var done = arguments[0];
        fetch('/aweme/v1/web/aweme/detail/?aweme_id=AWEME_ID&aid=6383&channel=channel_pc_web')
            .then(r => r.text())
            .then(t => { try { done(JSON.parse(t)); } catch(e) { done({raw: t.substring(0, 500)}); } })
            .catch(e => done({error: e.message}));
    """.replace('AWEME_ID', real_id))
    print(f'fetch 结果类型: {type(result).__name__}')
    if isinstance(result, dict):
        print(f'keys: {list(result.keys())[:10]}')
        if 'aweme_detail' in result:
            aw = result['aweme_detail']
            print(f'✅ title: {aw.get("desc","")[:50]}')
            v = aw.get('video', {})
            play = v.get('play_addr', {}).get('url_list', [])
            if play:
                print(f'✅ play_url: {play[0][:150]}')
        elif 'status_code' in result:
            print(f'status_code: {result["status_code"]}')
        elif 'raw' in result:
            print(f'raw: {result["raw"][:300]}')
        elif 'error' in result:
            print(f'error: {result["error"]}')
        else:
            print(json.dumps(result, ensure_ascii=False)[:300])
    else:
        print(f'返回非 dict: {str(result)[:200]}')
except Exception as e:
    print(f'fetch 异常: {type(e).__name__}: {str(e)[:150]}')

# 方案 2: 滚动触发视频加载，从 DOM 的 video 元素拿 blob src
print('\n=== 方案 2: video 元素 src ===')
for scroll_y in [300, 600, 900]:
    d.execute_script(f'window.scrollTo(0, {scroll_y});')
    time.sleep(0.8)
time.sleep(2)

try:
    videos = d.find_elements('tag name', 'video')
    print(f'video 元素数: {len(videos)}')
    for i, vid in enumerate(videos):
        src = vid.get_attribute('src')
        poster = vid.get_attribute('poster')
        print(f'  [{i}] src={str(src)[:100] if src else "None"}')
        print(f'      poster={str(poster)[:100] if poster else "None"}')
except Exception as e:
    print(f'video 搜索异常: {e}')

# 方案 3: 搜 HTML 里的 mp4 直链
print('\n=== 方案 3: HTML 正则搜 mp4 ===')
html = d.page_source
for pat in [r'https://[^"\']+douyinpic[^"\']+\.mp4[^"\']*',
            r'https://[^"\']+amemv[^"\']+\.mp4[^"\']*',
            r'"play_addr"[^}]*url_list[^]]*\[\d+\]\s*:\s*"([^"]+)"',
            r'"playwm"\s*:\s*"([^"]+)"']:
    ms = re.findall(pat, html)
    if ms:
        print(f'✅ pat={pat[:40]}... → {len(ms)} 个匹配')
        for m in ms[:3]:
            print(f'   {str(m)[:120]}')
    else:
        print(f'❌ pat={pat[:40]}... 无匹配')

# 方案 4: 所有 script 里找
print('\n=== 方案 4: search script text ===')
try:
    scripts = d.find_elements('tag name', 'script')
    print(f'script 数: {len(scripts)}')
    for i, s in enumerate(scripts):
        txt = s.get_attribute('textContent') or ''
        if 'play_addr' in txt or 'awemeDetail' in txt or 'playwm' in txt or '.mp4' in txt:
            idx = max(txt.find('play_addr'), txt.find('playwm'), txt.find('mp4'))
            print(f'  [{i}] 找到特征! context: ...{txt[max(0,idx-20):idx+200]}...')
except Exception as e:
    print(f'script 搜索异常: {e}')

d.quit()
print('\nDONE')
