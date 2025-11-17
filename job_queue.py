# ==== file: job_queue.py ====
"""
Модуль управления очередью задач обработки видео.
Содержит классы Job (отдельная задача) и JobQueue (очередь задач).
"""

from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from PyQt6.QtCore import QObject, pyqtSignal


class JobStatus(Enum):
    """Статусы задачи обработки видео."""
    QUEUED = "В очереди"
    PROCESSING = "В обработке"
    COMPLETED = "Готово"
    ERROR = "Ошибка"
    CANCELLED = "Отменено"


@dataclass
class Job:
    """
    Класс представляет отдельную задачу обработки видеофайла.
    
    Attributes:
        input_path: Путь к входному видеофайлу
        output_path: Путь к выходному видеофайлу
        settings: Словарь настроек обработки (формат, разрешение, fps, кодек и т.д.)
        preset_name: Название выбранного пресета
        status: Текущий статус задачи
        progress: Прогресс выполнения в процентах (0-100)
        error_message: Сообщение об ошибке (если есть)
    """
    input_path: str
    output_path: str
    settings: Dict[str, Any] = field(default_factory=dict)
    preset_name: str = "Кастомный"
    status: JobStatus = JobStatus.QUEUED
    progress: int = 0
    error_message: str = ""
    
    def get_output_format(self) -> str:
        """Возвращает формат выходного файла."""
        return self.settings.get('format', 'mp4')
    
    def reset(self):
        """Сбрасывает статус задачи для повторной обработки."""
        self.status = JobStatus.QUEUED
        self.progress = 0
        self.error_message = ""


class JobQueue(QObject):
    """
    Класс управления очередью задач обработки видео.
    Использует сигналы Qt для уведомления UI об изменениях.
    """
    
    # Сигналы для уведомления UI
    job_added = pyqtSignal(int)  # Индекс добавленной задачи
    job_removed = pyqtSignal(int)  # Индекс удалённой задачи
    job_updated = pyqtSignal(int)  # Индекс обновлённой задачи
    queue_cleared = pyqtSignal()  # Очередь очищена
    
    def __init__(self):
        """Инициализация очереди задач."""
        super().__init__()
        self._jobs: List[Job] = []
    
    def add_job(self, job: Job) -> int:
        """
        Добавляет задачу в очередь.
        
        Args:
            job: Объект задачи для добавления
            
        Returns:
            Индекс добавленной задачи
        """
        self._jobs.append(job)
        index = len(self._jobs) - 1
        self.job_added.emit(index)
        return index
    
    def remove_job(self, index: int) -> bool:
        """
        Удаляет задачу из очереди по индексу.
        
        Args:
            index: Индекс задачи для удаления
            
        Returns:
            True если задача успешно удалена, False иначе
        """
        if 0 <= index < len(self._jobs):
            # Не позволяем удалять задачу в процессе обработки
            if self._jobs[index].status == JobStatus.PROCESSING:
                return False
            
            del self._jobs[index]
            self.job_removed.emit(index)
            return True
        return False
    
    def clear_queue(self):
        """Очищает всю очередь (кроме задач в обработке)."""
        # Сохраняем только задачи в обработке
        processing_jobs = [job for job in self._jobs if job.status == JobStatus.PROCESSING]
        self._jobs = processing_jobs
        self.queue_cleared.emit()
    
    def get_job(self, index: int) -> Optional[Job]:
        """
        Возвращает задачу по индексу.
        
        Args:
            index: Индекс задачи
            
        Returns:
            Объект Job или None если индекс некорректен
        """
        if 0 <= index < len(self._jobs):
            return self._jobs[index]
        return None
    
    def update_job(self, index: int, **kwargs):
        """
        Обновляет параметры задачи.
        
        Args:
            index: Индекс задачи
            **kwargs: Параметры для обновления (status, progress, error_message и т.д.)
        """
        if 0 <= index < len(self._jobs):
            job = self._jobs[index]
            
            # Обновляем переданные параметры
            if 'status' in kwargs:
                job.status = kwargs['status']
            if 'progress' in kwargs:
                job.progress = kwargs['progress']
            if 'error_message' in kwargs:
                job.error_message = kwargs['error_message']
            
            self.job_updated.emit(index)
    
    def get_all_jobs(self) -> List[Job]:
        """Возвращает список всех задач."""
        return self._jobs.copy()
    
    def get_queued_jobs(self) -> List[tuple[int, Job]]:
        """
        Возвращает список задач со статусом "В очереди".
        
        Returns:
            Список кортежей (индекс, задача)
        """
        return [(i, job) for i, job in enumerate(self._jobs) if job.status == JobStatus.QUEUED]
    
    def get_statistics(self) -> Dict[str, int]:
        """
        Возвращает статистику по задачам.
        
        Returns:
            Словарь со статистикой: total, queued, processing, completed, error
        """
        stats = {
            'total': len(self._jobs),
            'queued': 0,
            'processing': 0,
            'completed': 0,
            'error': 0,
            'cancelled': 0
        }
        
        for job in self._jobs:
            if job.status == JobStatus.QUEUED:
                stats['queued'] += 1
            elif job.status == JobStatus.PROCESSING:
                stats['processing'] += 1
            elif job.status == JobStatus.COMPLETED:
                stats['completed'] += 1
            elif job.status == JobStatus.ERROR:
                stats['error'] += 1
            elif job.status == JobStatus.CANCELLED:
                stats['cancelled'] += 1
        
        return stats
    
    def __len__(self) -> int:
        """Возвращает количество задач в очереди."""
        return len(self._jobs)
