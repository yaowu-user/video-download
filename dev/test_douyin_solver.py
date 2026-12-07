"""测试 DouyinSolver 能否处理用户那条 jingxuan URL + 普通 video URL"""
import sys
sys.path.insert(0, r'D:\Trae\trae1\video-downloader\backend')

from douyin_downloader import DouyinDownloader

dl = DouyinDownloader(timeout=20)

# 1. 用户原始报错的 jingxuan URL
jingxuan = "https://www.douyin.com/jingxuan?modal_id=7693872561696278498"
# 2. 标准 video URL
video = "https://www.douyin.com/video/7693872561696278498"
# 3. 分享短链（如果能解析最好）
short = "https://v.douyin.com/iabcd123/"  # 可能不存在，只是测试路径

for label, url in [("jingxuan(用户的)", jingxuan), ("video/ 标准", video)]:
    print(f"\n{'='*50}")
    print(f"🔍 尝试解析 [{label}]: {url}")
    print(f"{'='*50}")
    try:
        info = dl.parse(url)
        print(f"  ✅ 成功!")
        print(f"     aweme_id : {info.aweme_id}")
        print(f"     标题     : {info.title[:60] if info.title else '(无)'}")
        print(f"     作者     : {info.author}")
        print(f"     封面     : {info.cover[:80] if info.cover else '(无)'}...")
        print(f"     无水印URL: {info.play_url[:80] if info.play_url else '(无)'}...")
        print(f"     时长     : {info.duration}ms")
        print(f"     是否图集 : {info.is_gallery}")
        print(f"     是否视频 : {info.is_video}")
    except Exception as e:
        print(f"  ❌ 失败: {type(e).__name__}: {e}")
