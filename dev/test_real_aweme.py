import undetected_chromedriver as uc
import time, re, json

o = uc.ChromeOptions()
o.add_argument('--headless=new')
o.add_argument('--window-size=1920,1080')

print('启动 UC Chrome...')
t0 = time.time()
d = uc.Chrome(options=o, version_main=154)
print(f'✅ 启动成功 ({time.time()-t0:.1f}s)')

real_id = '7689786168489402553'
url = f'https://www.douyin.com/video/{real_id}'
print(f'访问: {url}')
d.get(url)
time.sleep(5)

print(f'当前 URL: {d.current_url}')
print(f'页面标题: {d.title}')

html = d.page_source
ids = re.findall(r'/video/(\d{15,})', html)
print(f'页面含 aweme_ids: {ids[:3]}')

# play_addr
idx = html.find('play_addr')
if idx >= 0:
    ctx = html[max(0,idx-30):idx+300]
    print(f'✅ 找到 play_addr: ...{ctx}...')
else:
    print('❌ 没找到 play_addr')

# __NEXT_DATA__
try:
    next_el = d.find_element('id', '__NEXT_DATA__')
    data = json.loads(next_el.get_attribute('textContent'))
    pp = data.get('props', {}).get('pageProps', {})
    print(f'pageProps keys: {list(pp.keys())[:10]}')
    aweme = pp.get('awemeDetail') or pp.get('itemInfo', {}).get('itemStruct') or {}
    if aweme:
        t = aweme.get('desc', '')[:50]
        v = aweme.get('video', {})
        play = v.get('play_addr', {}).get('url_list', [])
        print(f'✅ title: {t}')
        if play:
            print(f'✅ play_url: {play[0][:120]}')
        else:
            print('❌ play_addr 无 url_list')
    else:
        print('❌ 没找到 awemeDetail')
except Exception as e:
    print(f'❌ __NEXT_DATA__ 解析: {type(e).__name__}: {str(e)[:100]}')

# cookie
cookies = d.get_cookies()
dy_cookies = [c for c in cookies if 'douyin' in c.get('domain','')]
print(f'\ndouyin cookie ({len(dy_cookies)}):')
for c in dy_cookies[:5]:
    print(f'  {c["name"]}={c["value"][:25]}...')

d.quit()
print('\nDONE')
