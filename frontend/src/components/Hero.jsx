import { Video, Globe, Zap, Download, Sparkles } from 'lucide-react';

/**
 * Hero 区域
 * - 渐变标题
 * - 浮动装饰图标
 * - 模糊光斑背景
 * - 扫描线装饰
 */
export default function Hero() {
  return (
    <section className="relative overflow-hidden min-h-[70vh] flex items-center justify-center px-6 py-16">
      {/* 背景装饰层 */}
      <div className="absolute inset-0 pointer-events-none">
        {/* 渐变扫描线 */}
        <div className="absolute top-0 left-0 w-full h-[2px] bg-gradient-to-r from-transparent via-blue-500/30 to-transparent animate-scan" />

        {/* 模糊光斑 */}
        <div className="absolute top-1/4 right-1/4 w-[400px] h-[400px] bg-blue-400/5 blur-[100px] rounded-full animate-pulse-soft" />
        <div className="absolute bottom-1/4 left-1/4 w-[350px] h-[350px] bg-indigo-400/5 blur-[90px] rounded-full animate-pulse-soft" style={{ animationDelay: '-1s' }} />

        {/* 浮动装饰图标 */}
        <div className="absolute top-[15%] right-[10%] text-blue-500/5 animate-float" style={{ animationDelay: '0s' }}>
          <Video size={120} strokeWidth={1.5} />
        </div>
        <div className="absolute top-[20%] left-[8%] text-indigo-500/5 animate-float" style={{ animationDelay: '-1.5s' }}>
          <Globe size={90} strokeWidth={1.5} />
        </div>
        <div className="absolute bottom-[25%] right-[15%] text-blue-600/5 animate-float" style={{ animationDelay: '-3s' }}>
          <Zap size={80} strokeWidth={1.5} />
        </div>
        <div className="absolute bottom-[20%] left-[12%] text-indigo-400/5 animate-float" style={{ animationDelay: '-0.5s' }}>
          <Download size={100} strokeWidth={1.5} />
        </div>
      </div>

      {/* 主内容 */}
      <div className="relative z-10 text-center max-w-3xl mx-auto">
        {/* 标签 */}
        <div className="inline-flex items-center gap-2 px-4 py-2 mb-6 rounded-full bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-100/50">
          <Sparkles className="w-4 h-4 text-blue-500" />
          <span className="text-sm font-medium text-blue-600">支持 3000+ 视频平台</span>
        </div>

        {/* 主标题 */}
        <h1 className="text-4xl sm:text-5xl md:text-6xl font-black tracking-tight text-gray-900 mb-6 leading-tight">
          一键下载{' '}
          <span className="bg-gradient-to-r from-blue-500 via-indigo-500 to-purple-500 bg-clip-text text-transparent">
            全网视频
          </span>
        </h1>

        {/* 副标题 */}
        <p className="text-lg sm:text-xl text-gray-500 mb-10 max-w-xl mx-auto leading-relaxed">
          YouTube、B站、抖音、Twitter、Instagram... 粘贴链接，立即下载。
          <span className="block mt-1 text-blue-500 font-medium">支持 4K 高清 · 批量下载 · 音频提取</span>
        </p>

        {/* CTA 按钮组 */}
        <div className="flex flex-col sm:flex-row gap-4 justify-center items-center">
          <a
            href="#downloader"
            className="group w-full sm:w-auto px-8 py-4 rounded-2xl bg-gradient-to-r from-blue-500 to-indigo-600 text-white font-bold text-lg shadow-lg shadow-blue-500/20 hover:shadow-xl hover:shadow-blue-500/30 hover:scale-[1.02] active:scale-[0.98] transition-all duration-200 flex items-center justify-center gap-2"
          >
            <Download className="w-5 h-5 group-hover:animate-bounce" />
            开始下载
          </a>
          <a
            href="#features"
            className="w-full sm:w-auto px-8 py-4 rounded-2xl bg-white text-gray-700 font-bold text-lg border border-gray-200 hover:border-blue-300 hover:text-blue-600 hover:bg-blue-50/50 transition-all duration-200"
          >
            了解更多
          </a>
        </div>
      </div>
    </section>
  );
}
