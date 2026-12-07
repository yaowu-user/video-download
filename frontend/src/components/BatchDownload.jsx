import { useState } from 'react';
import { Layers, Plus, Trash2, Download, Loader2 } from 'lucide-react';
import apiClient from '../api/client';

/**
 * 批量下载区域
 */
export default function BatchDownload() {
  const [urls, setUrls] = useState(['', '', '']);
  const [quality, setQuality] = useState('best');
  const [loading, setLoading] = useState(false);
  const [tasks, setTasks] = useState([]);

  const addUrl = () => {
    if (urls.length < 10) setUrls([...urls, '']);
  };

  const removeUrl = (index) => {
    if (urls.length > 1) {
      setUrls(urls.filter((_, i) => i !== index));
    }
  };

  const updateUrl = (index, value) => {
    const newUrls = [...urls];
    newUrls[index] = value;
    setUrls(newUrls);
  };

  const handleBatchDownload = async () => {
    const validUrls = urls.filter((u) => u.trim() && u.trim().startsWith('http'));
    if (validUrls.length === 0) {
      alert('请至少输入一个有效的视频链接');
      return;
    }

    setLoading(true);
    try {
      const res = await apiClient.batchDownload(validUrls, quality);
      setTasks(res.data);
      // 清空输入
      setUrls(['', '', '']);
    } catch (e) {
      alert(e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="px-6 py-12 relative z-10">
      <div className="max-w-2xl mx-auto">
        {/* 标题 */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center gap-2 px-4 py-2 mb-4 rounded-full bg-indigo-50 border border-indigo-100">
            <Layers className="w-4 h-4 text-indigo-500" />
            <span className="text-sm font-medium text-indigo-600">批量下载</span>
          </div>
          <h2 className="text-2xl sm:text-3xl font-bold text-gray-800">
            一次粘贴，批量下载
          </h2>
          <p className="text-gray-500 mt-2">每行一个链接，最多支持 10 个同时下载</p>
        </div>

        {/* 输入区 */}
        <div className="bg-white/70 backdrop-blur-2xl rounded-card shadow-card border border-white/50 p-6">
          <div className="space-y-3">
            {urls.map((url, index) => (
              <div key={index} className="flex gap-2">
                <input
                  type="url"
                  value={url}
                  onChange={(e) => updateUrl(index, e.target.value)}
                  placeholder={`链接 ${index + 1}`}
                  className="flex-1 px-4 py-3 rounded-xl bg-white border border-gray-200 focus:border-blue-300 focus:ring-2 focus:ring-blue-100 outline-none transition-all text-gray-700 placeholder-gray-400"
                />
                {urls.length > 1 && (
                  <button
                    onClick={() => removeUrl(index)}
                    className="px-3 text-gray-400 hover:text-red-500 hover:bg-red-50 rounded-xl transition-all"
                  >
                    <Trash2 className="w-5 h-5" />
                  </button>
                )}
              </div>
            ))}
          </div>

          {/* 添加行 + 清晰度选择 */}
          <div className="flex flex-wrap items-center justify-between gap-3 mt-4 pt-4 border-t border-gray-100">
            <div className="flex items-center gap-2">
              <button
                onClick={addUrl}
                disabled={urls.length >= 10}
                className="inline-flex items-center gap-1 px-3 py-2 rounded-lg text-blue-600 hover:bg-blue-50 disabled:opacity-50 disabled:cursor-not-allowed transition-all text-sm font-medium"
              >
                <Plus className="w-4 h-4" />
                添加链接
              </button>
            </div>

            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-500">清晰度:</span>
              <select
                value={quality}
                onChange={(e) => setQuality(e.target.value)}
                className="px-3 py-2 rounded-lg bg-white border border-gray-200 focus:border-blue-300 outline-none text-sm"
              >
                <option value="720p">720P</option>
                <option value="1080p">1080P</option>
                <option value="best">最佳</option>
                <option value="mp3">MP3音频</option>
              </select>
            </div>
          </div>

          {/* 批量下载按钮 */}
          <button
            onClick={handleBatchDownload}
            disabled={loading}
            className="w-full h-12 mt-4 rounded-2xl bg-gradient-to-r from-blue-500 to-indigo-600 text-white font-bold shadow-lg shadow-blue-500/20 hover:shadow-xl hover:shadow-blue-500/30 hover:scale-[1.02] active:scale-[0.98] transition-all duration-200 disabled:opacity-50 flex items-center justify-center gap-2"
          >
            {loading ? (
              <>
                <Loader2 className="w-5 h-5 animate-spin" />
                创建批量任务...
              </>
            ) : (
              <>
                <Download className="w-5 h-5" />
                批量下载 {urls.filter((u) => u.trim()).length} 个视频
              </>
            )}
          </button>
        </div>

        {/* 已创建任务列表 */}
        {tasks.length > 0 && (
          <div className="mt-6 bg-white/70 backdrop-blur-2xl rounded-2xl shadow-card-inner border border-white/50 p-5">
            <h3 className="font-bold text-gray-700 mb-3">下载任务 ({tasks.length})</h3>
            <div className="space-y-2">
              {tasks.map((task) => (
                <div key={task.task_id} className="flex items-center justify-between text-sm">
                  <span className="truncate flex-1 text-gray-600">
                    {task.url.substring(0, 50)}...
                  </span>
                  <span className={`ml-3 px-2 py-0.5 rounded-full text-xs font-medium ${
                    task.status === 'done' ? 'bg-green-100 text-green-600' :
                    task.status === 'failed' ? 'bg-red-100 text-red-600' :
                    'bg-blue-100 text-blue-600'
                  }`}>
                    {task.status}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
