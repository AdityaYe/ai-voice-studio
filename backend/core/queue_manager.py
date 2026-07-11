import asyncio
import uuid
import time
import sys
from typing import Any, AsyncIterator, Callable, Optional, TypeAlias

TaskUpdate: TypeAlias = dict[str, Any]
TaskPayload: TypeAlias = Callable[[str], AsyncIterator[TaskUpdate]]

class TaskStatus:
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    
class OutputRedirector:
    def __init__(self, queue_manager: 'TTSQueueManager', task_id: str):
        self.qm = queue_manager
        self.task_id = task_id
        self.original_stderr = sys.stderr
        self.original_stdout = sys.stdout
        self.current_line = ""

    def write(self, s: str):
        self.original_stdout.write(s)
        self.current_line += s
        if '\r' in self.current_line or '\n' in self.current_line:
            lines = self.current_line.replace('\r', '\n').split('\n')
            for line in lines[:-1]:
                line = line.strip()
                if line:
                    if self.task_id in self.qm.tasks:
                        pass
            self.current_line = lines[-1]

    def flush(self):
        self.original_stdout.flush()
        self.original_stderr.flush()

    def __enter__(self):
        sys.stderr = self
        sys.stdout = self
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.current_line.strip() and self.task_id in self.qm.tasks:
            self.qm.tasks[self.task_id]["logs"].append(self.current_line.strip())
        sys.stderr = self.original_stderr
        sys.stdout = self.original_stdout

class TTSQueueManager:
    def __init__(self):
        self.queue: asyncio.Queue[tuple[str, TaskPayload]] = asyncio.Queue()
        self.tasks: dict[str, dict[str, Any]] = {}
        self.worker_task: asyncio.Task[None] | None = None

    async def start_worker(self):
        if self.worker_task is None or self.worker_task.done():
            self.worker_task = asyncio.create_task(self._worker_loop())

    _EVICTION_DELAY_S = 600  # 10 minutes

    async def _evict_task(self, task_id: str):
        await asyncio.sleep(self._EVICTION_DELAY_S)
        if task_id in self.tasks:
            status = self.tasks[task_id].get("status")
            if status in (TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED):
                del self.tasks[task_id]
                print(f"[Queue] Evicted task {task_id} from memory")

    async def _worker_loop(self):
        while True:
            task_id, payload_func = await self.queue.get()

            if self.tasks.get(task_id, {}).get("status") == TaskStatus.CANCELLED:
                self.queue.task_done()
                asyncio.create_task(self._evict_task(task_id))
                continue

            self.update_task(task_id, status=TaskStatus.PROCESSING, progress=0, message="Starting generation...")

            try:
                with OutputRedirector(self, task_id):
                    async for update in payload_func(task_id):
                        task_state = self.tasks.get(task_id, {})
                        if task_state.get("status") == TaskStatus.CANCELLED:
                            if not task_state.get("finalize_on_cancel"):
                                break

                        progress = update.get("progress", self.tasks[task_id]["progress"])
                        message = update.get("message", "")
                        audio_url = update.get("audio_url", None)

                        if "current_item" in update:
                            self.tasks[task_id]["current_item"] = update["current_item"]
                        if "total_items" in update:
                            self.tasks[task_id]["total_items"] = update["total_items"]

                        if "segment_audio_b64" in update:
                            if "segments" not in self.tasks[task_id]:
                                self.tasks[task_id]["segments"] = []
                            self.tasks[task_id]["segments"].append({
                                "index": update.get("segment_index"),
                                "text": update.get("segment_text"),
                                "audio_b64": update["segment_audio_b64"]
                            })

                        if audio_url:
                            self.update_task(task_id, status=TaskStatus.COMPLETED, progress=100, message=message, audio_url=audio_url)
                        else:
                            self.add_log(task_id, message, progress)

            except Exception as e:
                self.update_task(task_id, status=TaskStatus.FAILED, message=f"Error: {str(e)}")
            finally:
                self.queue.task_done()
                asyncio.create_task(self._evict_task(task_id))

    def submit_task(self, payload_func: TaskPayload) -> str:
        task_id = str(uuid.uuid4())
        self.tasks[task_id] = {
            "id": task_id,
            "status": TaskStatus.QUEUED,
            "progress": 0,
            "logs": ["Task queued. Waiting for available resources..."],
            "audio_url": None,
            "created_at": time.time()
        }
        
        self.queue.put_nowait((task_id, payload_func))
        return task_id

    def get_active_task(self) -> dict[str, Any] | None:
        for task in self.tasks.values():
            if task.get("status") in (TaskStatus.QUEUED, TaskStatus.PROCESSING):
                return task
        return None

    def get_task(self, task_id: str) -> dict[str, Any] | None:
        return self.tasks.get(task_id)

    def update_task(
        self,
        task_id: str,
        status: str | None = None,
        progress: int | None = None,
        message: str | None = None,
        audio_url: str | None = None,
    ):
        if task_id in self.tasks:
            if status:
                self.tasks[task_id]["status"] = status
            if progress is not None:
                self.tasks[task_id]["progress"] = progress
            if message:
                self.add_log(task_id, message, progress)
            if audio_url:
                self.tasks[task_id]["audio_url"] = audio_url

    def add_log(self, task_id: str, message: str, progress: int | None = None):
        if task_id in self.tasks:
            timestamp = time.strftime("%H:%M:%S")
            self.tasks[task_id]["logs"].append(f"[{timestamp}] {message}")
            if progress is not None:
                self.tasks[task_id]["progress"] = progress

    def cancel_task(self, task_id: str, finalize: bool = False) -> bool:
        if task_id in self.tasks:
            current_status = self.tasks[task_id]["status"]
            if current_status in [TaskStatus.QUEUED, TaskStatus.PROCESSING]:
                self.tasks[task_id]["status"] = TaskStatus.CANCELLED
                self.tasks[task_id]["finalize_on_cancel"] = finalize
                self.add_log(task_id, f"✗ Generation cancelled by user.{' Finalizing partial audio...' if finalize else ''}")
                return True
        return False

queue_manager = TTSQueueManager()