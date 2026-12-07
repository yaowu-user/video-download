// API 客户端封装

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000';
const FETCH_TIMEOUT_MS = 180000; // 3 分钟，/api/info 解析可能需要较长时间

// 通用请求函数
async function request(endpoint, options = {}) {
  const url = `${API_BASE}${endpoint}`;
  const headers = {
    'Content-Type': 'application/json',
    ...options.headers,
  };

  // 超时兜底：永远不让 UI 卡死在 loading
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), FETCH_TIMEOUT_MS);

  try {
    const response = await fetch(url, { ...options, headers, signal: controller.signal });
    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || `请求失败 (${response.status})`);
    }

    return data;
  } catch (error) {
    if (error.name === 'AbortError') {
      throw new Error('请求超时，请检查网络或稍后再试（解析 YouTube / 抖音可能需要 10-30 秒）');
    }
    if (error.name === 'TypeError') {
      throw new Error('无法连接到服务器，请确认后端服务已启动');
    }
    throw error;
  } finally {
    clearTimeout(timer);
  }
}

// 获取视频信息
export async function getVideoInfo(url) {
  return request('/api/info', {
    method: 'POST',
    body: JSON.stringify({ url }),
  });
}

// 创建下载任务
export async function createDownload(url, quality = 'best') {
  return request('/api/download', {
    method: 'POST',
    body: JSON.stringify({ url, quality }),
  });
}

// 批量下载
export async function batchDownload(urls, quality = 'best') {
  return request('/api/batch-download', {
    method: 'POST',
    body: JSON.stringify({ urls, quality }),
  });
}

// 查询任务状态
export async function getTaskStatus(taskId) {
  return request(`/api/status/${taskId}`);
}

// 获取可下载的文件URL
export function getFileUrl(taskId) {
  return `${API_BASE}/api/file/${taskId}`;
}

// 获取所有任务
export async function listAllTasks() {
  return request('/api/tasks');
}

// 删除任务
export async function deleteTask(taskId) {
  return request(`/api/tasks/${taskId}`, { method: 'DELETE' });
}

// 获取清晰度选项
export async function getQualities() {
  return request('/api/qualities');
}

export const apiClient = {
  getVideoInfo,
  createDownload,
  batchDownload,
  getTaskStatus,
  getFileUrl,
  listAllTasks,
  deleteTask,
  getQualities,
};

export default apiClient;
