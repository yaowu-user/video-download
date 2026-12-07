"""直接调用 yt_dlp_service 看内部 errors"""
import sys
sys.path.insert(0, 'backend')
from ytdlp_service import yt_dlp_service

# 先给个 monkey-patch 看内部
original = yt_dlp_service.get_video_info.__func__

def patched(self, url):
    url2, _ = self.normalize_url(url)
    errors = []
    try:
        opts1 = self._build_ydl_opts(url2, {'skip_download': True, 'extract_flat': False}, use_cookies=True)
        import yt_dlp
        with yt_dlp.YoutubeDL(opts1) as ydl:
            info = ydl.extract_info(url2, download=False)
        print(f"✅ opts1 成功! info keys: {list(info.keys())[:15]}")
        print(f"   title={info.get('title')!r}")
        print(f"   duration={info.get('duration')!r}")
        print(f"   uploader={info.get('uploader')!r}")
        fmt_count = len(info.get('formats', []))
        print(f"   formats count={fmt_count}")
        return self._format_info(info)
    except Exception as e:
        errors.append(f"yt-dlp(cookie): {type(e).__name__}: {str(e)[:200]}")
        print(f"❌ opts1 失败: {errors[-1]}")

    try:
        opts2 = self._build_ydl_opts(url2, {'skip_download': True, 'extract_flat': False}, use_cookies=False)
        import yt_dlp
        with yt_dlp.YoutubeDL(opts2) as ydl:
            info = ydl.extract_info(url2, download=False)
        print(f"✅ opts2 成功!")
        return self._format_info(info)
    except Exception as e:
        errors.append(f"yt-dlp(无cookie): {type(e).__name__}: {str(e)[:200]}")
        print(f"❌ opts2 失败: {errors[-1]}")

    is_douyin = self._is_douyin_url(url2)
    if is_douyin:
        result = self._try_douyin_solver(url2, download=False)
        if result:
            return self._wrap_douyin_solver_result(result, url2)
        errors.append("DouyinSolver: 也失败（需要cookie）")

    for e in errors:
        print(f"  ERR: {e}")
    raise ValueError(self._friendly_error(errors[-1], url))

# 测 B站
print("="*60)
print("B站: https://www.bilibili.com/video/BV1GJ411x7h7")
print("="*60)
try:
    r = patched(yt_dlp_service, "https://www.bilibili.com/video/BV1GJ411x7h7")
    print(f"返回: {json.dumps(r, ensure_ascii=False)[:300]}")
except Exception as e:
    print(f"❌ 最终异常: {e}")

print("\n" + "="*60)
print("抖音: jingxuan")
print("="*60)
try:
    r = patched(yt_dlp_service, "https://www.douyin.com/jingxuan?modal_id=7616525576125676338")
    print(f"返回: {json.dumps(r, ensure_ascii=False)[:300]}")
except Exception as e:
    print(f"❌ 最终异常: {e}")
