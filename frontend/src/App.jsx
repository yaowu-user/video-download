import { useState } from 'react';
import Hero from './components/Hero';
import URLInput from './components/URLInput';
import VideoInfo from './components/VideoInfo';
import BatchDownload from './components/BatchDownload';
import Pricing from './components/Pricing';
import Footer from './components/Footer';
import apiClient from './api/client';

function App() {
  const [videoInfo, setVideoInfo] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // 解析视频信息
  const handleParse = async (url) => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiClient.getVideoInfo(url);
      setVideoInfo(res.data);
    } catch (e) {
      setError(e.message);
      setVideoInfo(null);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-gray-50 via-white to-blue-50/30">
      {/* 顶部导航栏 */}
      <header className="sticky top-0 z-50 bg-white/80 backdrop-blur-xl border-b border-gray-100">
        <div className="max-w-6xl mx-auto px-6 py-3 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-9 h-9 rounded-2xl bg-gradient-to-br from-blue-500 to-indigo-600 flex items-center justify-center shadow-lg shadow-blue-500/20">
              <span className="text-white font-black text-lg">↓</span>
            </div>
            <span className="text-lg font-black text-gray-800 tracking-tight">视频下载器</span>
          </div>

          <nav className="hidden sm:flex items-center gap-6 text-sm font-medium text-gray-500">
            <a href="#downloader" className="hover:text-blue-500 transition-colors">开始下载</a>
            <a href="#batch" className="hover:text-blue-500 transition-colors">批量下载</a>
            <a href="#features" className="hover:text-blue-500 transition-colors">价格方案</a>
          </nav>

          <button className="px-4 py-2 rounded-xl bg-gradient-to-r from-blue-500 to-indigo-600 text-white text-sm font-bold shadow-md shadow-blue-500/20 hover:shadow-lg hover:scale-105 active:scale-95 transition-all">
            开始使用
          </button>
        </div>
      </header>

      {/* 主要内容 */}
      <main>
        {/* Hero 区 */}
        <Hero />

        {/* URL 输入 + 视频信息 */}
        <div id="downloader">
          <URLInput onParse={handleParse} loading={loading} />

          {/* 错误提示 */}
          {error && (
            <div className="max-w-2xl mx-auto px-6 pb-4">
              <div className="p-4 rounded-2xl bg-red-50 border border-red-200 text-red-600 text-sm">
                ⚠️ {error}
              </div>
            </div>
          )}

          {/* 视频信息 */}
          {videoInfo && <VideoInfo info={videoInfo} />}
        </div>

        {/* 分割装饰 */}
        <div className="max-w-2xl mx-auto px-6 py-8">
          <div className="flex items-center gap-4">
            <div className="flex-1 h-px bg-gradient-to-r from-transparent via-gray-200 to-transparent" />
            <span className="text-sm text-gray-400 font-medium">更多功能</span>
            <div className="flex-1 h-px bg-gradient-to-r from-transparent via-gray-200 to-transparent" />
          </div>
        </div>

        {/* 批量下载 */}
        <div id="batch">
          <BatchDownload />
        </div>

        {/* 价格方案 */}
        <Pricing />
      </main>

      {/* 页脚 */}
      <Footer />
    </div>
  );
}

export default App;
