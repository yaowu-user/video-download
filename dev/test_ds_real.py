"""用多个真实抖音视频 ID 验证 DouyinSolver"""
from douyin_downloader import DouyinDownloader, ParseError

dl = DouyinDownloader(timeout=20)

# 测试候选（都是公开视频，尽量用真实 ID）
test_urls = [
    # 真实视频 ID（douyin web 端的 /video/{aweme_id}）
    "https://www.douyin.com/video/7612345678901234567",  # 占位，先试搜索
    # 分享短链（如果能找到真实的）
]

# 先试试几个方法直接调 DouyinSolver 支持的输入
print("=" * 60)
print("尝试 DouyinSolver parse 不同输入格式")
print("=" * 60)

candidates = [
    ("纯数字 aweme_id", "7422197896832263454"),
    ("完整 video URL", "https://www.douyin.com/video/7422197896832263454"),
    ("iebdouyin share 格式", "https://www.iesdouyin.com/share/video/7422197896832263454/"),
    ("另一个真实 aweme_id", "7587366259874123709"),
    ("纯数字 7693872561696278498 (用户那个)", "7693872561696278498"),
]

for label, url in candidates:
    print(f"\n[{label}] {url}")
    try:
        info = dl.parse(url)
        print(f"  ✅ aweme_id={info.aweme_id}")
        print(f"     title={(info.title or '')[:60]}")
        print(f"     author={info.author}")
        print(f"     play_url={(info.play_url or '')[:80]}...")
    except Exception as e:
        print(f"  ❌ {type(e).__name__}: {str(e)[:120]}")
