"""yt-dlp 抖音 verbose 探测 - 看它卡在哪一步"""
import yt_dlp

aweme_id = "7616525576125676338"
video_url = f"https://www.douyin.com/video/{aweme_id}"

opts_list = [
    ("默认 (无cookie)", {}),
    ("强制iPhone UA + Referer", {
        'http_headers': {
            'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1',
            'Referer': 'https://www.douyin.com/',
        }
    }),
    ("显式 extractor_args douyin", {
        'extractor_args': {
            'douyin': {'prefer_playwright': ['True']},
        },
        'http_headers': {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        }
    }),
]

for label, extra in opts_list:
    print(f"\n{'='*60}")
    print(f"方案: {label}")
    print(f"{'='*60}")
    opts = {'quiet': False, 'verbose': True, 'skip_download': True, 'no_warnings': False}
    opts.update(extra)
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(video_url, download=False)
        print(f"  ✅ 成功! title={info.get('title','?')[:60]}")
        print(f"     可用格式数: {len(info.get('formats', []))}")
    except Exception as e:
        err = str(e)
        print(f"  ❌ 失败: {type(e).__name__}")
        # 只打印抖音相关关键行
        for line in err.split('\n'):
            if any(kw in line.lower() for kw in ['error', 'douyin', 'http', 'cookie', 'x-bogus', 'mstoken', 'block', 'sign', 'detail']):
                print(f"     {line[:120]}")
        if len(err.split('\n')) > 20:
            print(f"     ... (共 {len(err.split(chr(10)))} 行，截断)")
