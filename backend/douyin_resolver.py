"""抖音解析兼容层 - 优先 undetected-chromedriver 终极方案"""

def get_pw_douyin():
    # 优先 douyin_final（undetected-chromedriver + 浏览器上下文 fetch）
    try:
        from douyin_final import parse, get_cookie_file
        # 返回一个兼容对象
        class _Resolver:
            available = True
            def parse(self, url, download=False):
                return parse(url, download=False)
            def get_cookie_file(self):
                return get_cookie_file()
        return _Resolver()
    except ImportError:
        pass

    # Fallback: Selenium 标准模式
    try:
        from douyin_selenium import get_pw_douyin as _sel_fn
        return _sel_fn()
    except ImportError:
        pass

    # Fallback: Playwright
    try:
        from douyin_pw import PlaywrightDouyinParser
        pw = PlaywrightDouyinParser()
        return pw if pw.available else None
    except ImportError:
        pass

    return None
