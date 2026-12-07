import { Heart } from 'lucide-react';

/**
 * 页脚
 */
export default function Footer() {
  return (
    <footer className="relative z-10 px-6 py-12 border-t border-gray-100 bg-white/50 backdrop-blur-sm">
      <div className="max-w-4xl mx-auto">
        <div className="grid sm:grid-cols-2 md:grid-cols-4 gap-8 mb-8">
          {/* Brand */}
          <div className="sm:col-span-2 md:col-span-1">
            <div className="flex items-center gap-2 mb-3">
              <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-blue-500 to-indigo-600 flex items-center justify-center">
                <span className="text-white font-bold text-sm">↓</span>
              </div>
              <span className="font-bold text-gray-800">视频下载器</span>
            </div>
            <p className="text-sm text-gray-500 leading-relaxed">
              基于 yt-dlp 打造的多平台视频下载工具，让下载更简单。
            </p>
          </div>

          {/* Links */}
          <div>
            <h4 className="font-bold text-gray-700 mb-3">产品</h4>
            <ul className="space-y-2 text-sm text-gray-500">
              <li><a href="#" className="hover:text-blue-500 transition-colors">下载工具</a></li>
              <li><a href="#" className="hover:text-blue-500 transition-colors">批量下载</a></li>
              <li><a href="#" className="hover:text-blue-500 transition-colors">音频提取</a></li>
              <li><a href="#" className="hover:text-blue-500 transition-colors">API 文档</a></li>
            </ul>
          </div>

          <div>
            <h4 className="font-bold text-gray-700 mb-3">支持</h4>
            <ul className="space-y-2 text-sm text-gray-500">
              <li><a href="#" className="hover:text-blue-500 transition-colors">帮助中心</a></li>
              <li><a href="#" className="hover:text-blue-500 transition-colors">常见问题</a></li>
              <li><a href="#" className="hover:text-blue-500 transition-colors">联系我们</a></li>
              <li><a href="#" className="hover:text-blue-500 transition-colors">反馈建议</a></li>
            </ul>
          </div>

          <div>
            <h4 className="font-bold text-gray-700 mb-3">法律</h4>
            <ul className="space-y-2 text-sm text-gray-500">
              <li><a href="#" className="hover:text-blue-500 transition-colors">服务条款</a></li>
              <li><a href="#" className="hover:text-blue-500 transition-colors">隐私政策</a></li>
              <li><a href="#" className="hover:text-blue-500 transition-colors">免责声明</a></li>
            </ul>
          </div>
        </div>

        {/* 免责声明 */}
        <div className="py-4 border-t border-gray-100 text-center text-xs text-gray-400">
          <p className="mb-2">
            ⚠️ 本站仅支持下载公开可访问的视频内容。请遵守相关法律法规和平台服务条款，不要下载用于商业用途或侵权的内容。
          </p>
        </div>

        {/* Copyright */}
        <div className="text-center text-sm text-gray-400 pt-4 border-t border-gray-100">
          <p className="flex items-center justify-center gap-1">
            Made with <Heart className="w-4 h-4 text-red-400 fill-red-400" /> 
            using <a href="https://github.com/yt-dlp/yt-dlp" target="_blank" rel="noopener" className="hover:text-blue-500">yt-dlp</a>
          </p>
          <p className="mt-1">© {new Date().getFullYear()} 万能视频下载. All rights reserved.</p>
        </div>
      </div>
    </footer>
  );
}
