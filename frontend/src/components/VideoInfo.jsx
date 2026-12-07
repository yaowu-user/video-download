import { useState, useEffect } from 'react';
import { Download, Clock, User, Play, Loader2, CheckCircle2, AlertCircle } from 'lucide-react';
import apiClient from '../api/client';

/**
 * 视频信息展示 + 下载控件
 */
export default function VideoInfo({ info, onDownload }) {
  const [selectedQuality, setSelectedQuality] = useState('best');
  const [downloading, setDownloading] = useState(false);
  const [taskId, setTaskId] = useState(null);
  const [progress, setProgress] = useState(0);
  const [status, setStatus] = useState(null);

  // 轮询下载进度
  useEffect(() => {
    if (!taskId || status === 'done' || status === 'failed') return;

    const interval = setInterval(async () => {
      try {
        const res = await apiClient.getTaskStatus(taskId);
        const data = res.data;
        setProgress(data.progress);
        setStatus(data.status);

        if (data.status === 'done' || data.status === 'failed') {
          clearInterval(interval);
        }
      } catch (e) {
        console.error('获取状态失败', e);
      }
    }, 1000);

    return () => clearInterval(interval);
  }, [taskId, status]);

  const handleDownload = async () => {
    if (!info || downloading) return;
    setDownloading(true);
    try {
      const res = await apiClient.createDownload(info.webpage_url || info.id, selectedQuality);
      setTaskId(res.data.task_id);
      setStatus(res.data.status);
      setProgress(0);
    } catch (e) {
      alert(e.message);
    } finally {
      setDownloading(false);
    }
  };

  if (!info) return null;

  const duration = info.duration_string || '';
  // 优先使用代理后的封面 URL（绕过防盗链/CORS），fallback 到原始 URL
  const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000';
  const thumbnailUrl = info.thumbnail_proxied
    ? `${API_BASE}${info.thumbnail_proxied}`
    : info.thumbnail;

  return (
    <section className="px-6 pb-8 relative z-10">
      <div className="max-w-2xl mx-auto">
        <div className="bg-white/70 backdrop-blur-2xl rounded-card shadow-card border border-white/50 overflow-hidden">
          {/* 视频封面 + 信息 */}
          <div className="flex flex-col sm:flex-row">
            {/* 封面 */}
            <div className="relative w-full sm:w-48 h-48 sm:h-auto bg-gray-100 flex-shrink-0">
              {thumbnailUrl ? (
                <img
                  src={thumbnailUrl}
                  alt={info.title}
                  className="w-full h-full object-cover"
                  onError={(e) => {
                    // 代理也失败的话，回退到原始 URL 或者隐藏
                    if (thumbnailUrl !== info.thumbnail && info.thumbnail) {
                      e.target.src = info.thumbnail;
                    } else {
                      e.target.style.display = 'none';
                      e.target.nextSibling?.style?.setAttribute('display', 'flex');
                    }
                  }}
                />
              ) : null}
              {!thumbnailUrl && (
                <div className="w-full h-full flex items-center justify-center text-gray-300">
                  <Play className="w-16 h-16" />
                </div>
              )}
              {duration && (
                <span className="absolute bottom-2 right-2 px-2 py-1 text-xs font-medium bg-black/70 text-white rounded">
                  {duration}
                </span>
              )}
            </div>

            {/* 信息 */}
            <div className="p-5 flex-1">
              <h3 className="text-lg font-bold text-gray-800 mb-2 line-clamp-2">
                {info.title}
              </h3>
              <div className="flex flex-wrap items-center gap-3 text-sm text-gray-500">
                {info.uploader && (
                  <span className="inline-flex items-center gap-1">
                    <User className="w-4 h-4" />
                    {info.uploader}
                  </span>
                )}
                {info.extractor && (
                  <span className="px-2 py-0.5 text-xs rounded-full bg-blue-50 text-blue-600 font-medium">
                    {info.extractor}
                  </span>
                )}
              </div>
            </div>
          </div>

          {/* 分割线 */}
          <div className="h-px bg-gradient-to-r from-transparent via-gray-200 to-transparent" />

          {/* 下载控制 */}
          <div className="p-5 space-y-4">
            {/* 清晰度选择 */}
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-sm font-medium text-gray-600 mr-2">清晰度:</span>
              {[
                { key: '720p', label: '720P', locked: false },
                { key: '1080p', label: '1080P', locked: false },
                { key: 'best', label: '最佳', locked: false },
                { key: 'mp3', label: 'MP3音频', locked: false },
              ].map((opt) => (
                <button
                  key={opt.key}
                  onClick={() => setSelectedQuality(opt.key)}
                  className={`px-3 py-1.5 text-sm font-medium rounded-full border transition-all ${
                    selectedQuality === opt.key
                      ? 'bg-gradient-to-r from-blue-500 to-indigo-600 text-white border-transparent shadow-md shadow-blue-500/20'
                      : 'bg-white text-gray-600 border-gray-200 hover:border-blue-300 hover:text-blue-600'
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>

            {/* 下载进度显示 */}
            {taskId && (
              <div className="bg-gray-50 rounded-xl p-4">
                {status === 'downloading' || status === 'processing' ? (
                  <div className="space-y-2">
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-gray-600 flex items-center gap-2">
                        <Loader2 className="w-4 h-4 animate-spin text-blue-500" />
                        {status === 'processing' ? '处理中...' : '下载中...'}
                      </span>
                      <span className="font-bold text-blue-600">{progress.toFixed(1)}%</span>
                    </div>
                    <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-gradient-to-r from-blue-500 to-indigo-600 transition-all duration-300 rounded-full"
                        style={{ width: `${progress}%` }}
                      />
                    </div>
                  </div>
                ) : status === 'done' ? (
                  <div className="flex items-center justify-between">
                    <span className="text-green-600 flex items-center gap-2 font-medium">
                      <CheckCircle2 className="w-5 h-5" />
                      下载完成！
                    </span>
                    <a
                      href={apiClient.getFileUrl(taskId)}
                      download
                      className="px-4 py-2 rounded-xl bg-gradient-to-r from-green-500 to-emerald-600 text-white text-sm font-bold hover:scale-105 active:scale-95 transition-all"
                    >
                      保存到本地
                    </a>
                  </div>
                ) : status === 'failed' ? (
                  <div className="text-red-600 flex items-center gap-2">
                    <AlertCircle className="w-5 h-5" />
                    下载失败，请重试或换一个链接
                  </div>
                ) : null}
              </div>
            )}

            {/* 下载按钮 */}
            {!taskId || status === 'failed' ? (
              <button
                onClick={handleDownload}
                disabled={downloading}
                className="w-full h-12 rounded-2xl bg-gradient-to-r from-blue-500 to-indigo-600 text-white font-bold shadow-lg shadow-blue-500/20 hover:shadow-xl hover:shadow-blue-500/30 hover:scale-[1.02] active:scale-[0.98] transition-all duration-200 disabled:opacity-50 flex items-center justify-center gap-2"
              >
                {downloading ? (
                  <>
                    <Loader2 className="w-5 h-5 animate-spin" />
                    创建下载任务...
                  </>
                ) : (
                  <>
                    <Download className="w-5 h-5" />
                    下载视频
                  </>
                )}
              </button>
            ) : null}
          </div>
        </div>
      </div>
    </section>
  );
}
