import { useState } from 'react';
import { Link2, Loader2, Sparkles, PlayCircle, Tv, Music } from 'lucide-react';

/**
 * URL 输入卡片 - 玻璃态设计
 */
export default function URLInput({ onParse, loading }) {
  const [url, setUrl] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!url.trim()) return;
    await onParse(url.trim());
  };

  const handlePaste = async (e) => {
    // Ctrl+V 自动触发解析
    if (e.ctrlKey && e.key === 'v') {
      // 让浏览器先粘贴
      setTimeout(() => {
        const newUrl = document.getElementById('url-input')?.value;
        if (newUrl) {
          setUrl(newUrl);
          onParse(newUrl);
        }
      }, 100);
    }
  };

  return (
    <section id="downloader" className="relative z-10 py-16 px-6">
      <div className="max-w-2xl mx-auto">
        {/* 玻璃态卡片 */}
        <div className="relative bg-white/70 backdrop-blur-2xl rounded-card shadow-card overflow-hidden animate-tilt border border-white/50">
          {/* 顶部渐变装饰条 */}
          <div className="absolute top-0 left-0 w-full h-[4px] bg-gradient-to-r from-indigo-400/30 via-blue-500/30 to-indigo-400/30" />

          {/* 卡片内容 */}
          <div className="p-8 sm:p-10">
            {/* 输入框 */}
            <form onSubmit={handleSubmit} className="space-y-6">
              <div className="relative">
                <div className="absolute inset-0 bg-gradient-to-r from-blue-500/10 to-indigo-500/10 rounded-2xl blur-xl opacity-50" />
                <div className="relative flex items-center bg-white rounded-2xl shadow-card-inner border border-gray-100 focus-within:border-blue-300 focus-within:ring-2 focus-within:ring-blue-100 transition-all">
                  <div className="pl-5 text-gray-400">
                    <Link2 className="w-5 h-5" />
                  </div>
                  <input
                    id="url-input"
                    type="url"
                    value={url}
                    onChange={(e) => setUrl(e.target.value)}
                    onKeyDown={handlePaste}
                    placeholder="粘贴视频链接，支持 YouTube / B站 / 抖音 / Twitter ..."
                    className="flex-1 px-4 py-5 text-base text-gray-800 placeholder-gray-400 bg-transparent rounded-2xl outline-none"
                    disabled={loading}
                  />
                  {url && (
                    <button
                      type="button"
                      onClick={() => setUrl('')}
                      className="pr-4 text-gray-400 hover:text-gray-600 transition-colors"
                    >
                      ✕
                    </button>
                  )}
                </div>
              </div>

              {/* 主按钮 */}
              <button
                type="submit"
                disabled={!url.trim() || loading}
                className="w-full h-14 rounded-2xl bg-gradient-to-r from-blue-500 to-indigo-600 text-white font-bold text-lg shadow-lg shadow-blue-500/20 hover:shadow-xl hover:shadow-blue-500/30 hover:scale-[1.02] active:scale-[0.98] transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:scale-100 flex items-center justify-center gap-2"
              >
                {loading ? (
                  <>
                    <Loader2 className="w-5 h-5 animate-spin" />
                    解析中...
                  </>
                ) : (
                  <>
                    <Sparkles className="w-5 h-5" />
                    立即解析
                  </>
                )}
              </button>
            </form>

            {/* 支持平台标签 */}
            <div className="mt-6 flex flex-wrap items-center justify-center gap-2 text-xs text-gray-500">
              <span className="mr-1">支持:</span>
              {[
                { icon: PlayCircle, name: 'YouTube', color: 'text-red-500' },
                { icon: Tv, name: 'Bilibili', color: 'text-pink-500' },
                { icon: Music, name: '抖音/TikTok', color: 'text-gray-800' },
              ].map(({ icon: Icon, name, color }) => (
                <span
                  key={name}
                  className={`inline-flex items-center gap-1 px-3 py-1 rounded-full bg-gray-50 border border-gray-100 ${color}`}
                >
                  <Icon className="w-3 h-3" />
                  {name}
                </span>
              ))}
              <span className="text-gray-400">等 3000+</span>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
