# 前端（React + Vite）

视频下载器前端，使用 React 19 + Vite + TailwindCSS 构建。

## 启动

```bash
npm install
npm run dev
```

默认访问 <http://localhost:5173>，后端 API 默认指向 `http://localhost:8000`。

如需修改后端地址，在 `frontend/` 下新建 `.env`：

```env
VITE_API_BASE=http://localhost:8000
```

## 构建

```bash
npm run build
npm run preview
```

项目整体说明、后端启动方式与 API 文档请见仓库根目录的 [README](../README.md)。
