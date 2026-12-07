"""下载任务管理器 - 内存中管理所有下载任务状态"""
import threading
import time
import uuid
from typing import Dict, Optional
from dataclasses import dataclass, field
from enum import Enum


class TaskStatus(str, Enum):
    PENDING = "pending"
    DOWNLOADING = "downloading"
    PROCESSING = "processing"
    DONE = "done"
    FAILED = "failed"


@dataclass
class DownloadTask:
    """下载任务数据类"""
    task_id: str
    url: str
    quality: str
    status: TaskStatus = TaskStatus.PENDING
    progress: float = 0.0
    filename: Optional[str] = None
    filepath: Optional[str] = None
    title: Optional[str] = None
    error: Optional[str] = None
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None

    def to_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            "url": self.url,
            "quality": self.quality,
            "status": self.status.value,
            "progress": self.progress,
            "filename": self.filename,
            "title": self.title,
            "error": self.error,
            "created_at": self.created_at,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
        }


class TaskManager:
    """线程安全的任务管理器"""

    def __init__(self):
        self._tasks: Dict[str, DownloadTask] = {}
        self._lock = threading.Lock()

    def create_task(self, url: str, quality: str = "best") -> DownloadTask:
        """创建新任务"""
        task_id = uuid.uuid4().hex[:16]
        task = DownloadTask(task_id=task_id, url=url, quality=quality)
        with self._lock:
            self._tasks[task_id] = task
        return task

    def get_task(self, task_id: str) -> Optional[DownloadTask]:
        """获取任务"""
        with self._lock:
            return self._tasks.get(task_id)

    def update_task(self, task_id: str, **kwargs) -> Optional[DownloadTask]:
        """更新任务属性"""
        with self._lock:
            task = self._tasks.get(task_id)
            if task:
                for key, value in kwargs.items():
                    if hasattr(task, key):
                        setattr(task, key, value)
            return task

    def set_progress(self, task_id: str, progress: float) -> None:
        """更新进度"""
        with self._lock:
            task = self._tasks.get(task_id)
            if task:
                task.progress = max(0.0, min(100.0, progress))

    def list_tasks(self) -> list:
        """列出所有任务"""
        with self._lock:
            return [t.to_dict() for t in self._tasks.values()]

    def remove_task(self, task_id: str) -> bool:
        """删除任务"""
        with self._lock:
            return self._tasks.pop(task_id, None) is not None


# 全局单例
task_manager = TaskManager()
