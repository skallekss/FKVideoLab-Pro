# ==== file: config.py ====
"""
Модуль конфигурации приложения.
Содержит константы, настройки по умолчанию и пути к ресурсам.
"""

import os
from pathlib import Path


class Config:
    """Класс с конфигурацией приложения."""
    
    # Название приложения
    APP_NAME = "FKVideoLab Pro"
    APP_VERSION = "1.0.0"
    
    # Путь к ffmpeg (относительно корня проекта или абсолютный)
    # По умолчанию ищем в подпапке ffmpeg/bin
    BASE_DIR = Path(__file__).parent
    FFMPEG_DIR = BASE_DIR / "ffmpeg" / "bin"
    FFMPEG_PATH = FFMPEG_DIR / "ffmpeg.exe"
    FFPROBE_PATH = FFMPEG_DIR / "ffprobe.exe"
    
    # Папка для логов
    LOGS_DIR = BASE_DIR / "logs"
    
    # Суффикс для выходных файлов
    OUTPUT_SUFFIX = "_fkvlab"
    
    # Поддерживаемые форматы видео
    SUPPORTED_FORMATS = ["mp4", "mov", "mkv", "avi", "webm", "flv"]
    
    # Настройки окна приложения
    WINDOW_WIDTH = 1400
    WINDOW_HEIGHT = 900
    WINDOW_MIN_WIDTH = 1000
    WINDOW_MIN_HEIGHT = 700
    
    # Цветовая схема (тёмная тема)
    COLORS = {
        'background': '#1e1e1e',
        'panel': '#2d2d2d',
        'panel_light': '#3d3d3d',
        'border': '#555555',
        'text': '#e0e0e0',
        'text_secondary': '#a0a0a0',
        'accent': '#007acc',
        'accent_hover': '#0098ff',
        'success': '#4caf50',
        'error': '#f44336',
        'warning': '#ff9800',
    }
    
    # Настройки по умолчанию для обработки видео
    DEFAULT_SETTINGS = {
        'format': 'mp4',
        'resolution': 'original',  # или '1920x1080', '1280x720', '3840x2160'
        'fps': 'original',  # или 24, 30, 60
        'bitrate': '8M',
        'mode': 'cpu',  # cpu или gpu
        'codec': 'libx264',
        'watermark_enabled': False,
        'watermark_path': '',
        'watermark_position': 'top_right',
    }
    
    # Доступные разрешения
    RESOLUTIONS = {
        'original': 'Оригинал',
        '1280x720': '720p',
        '1920x1080': '1080p',
        '3840x2160': '4K',
    }
    
    # Доступные FPS
    FPS_OPTIONS = {
        'original': 'Оригинал',
        '24': '24',
        '30': '30',
        '60': '60',
    }
    
    # Позиции водяного знака
    WATERMARK_POSITIONS = {
        'top_left': 'Левый верхний',
        'top_right': 'Правый верхний',
        'bottom_left': 'Левый нижний',
        'bottom_right': 'Правый нижний',
    }
    
    # Кодеки
    CPU_CODECS = {
        'libx264': 'H.264 (CPU)',
        'libx265': 'H.265/HEVC (CPU)',
    }
    
    GPU_CODECS = {
        'h264_nvenc': 'H.264 NVENC (NVIDIA)',
        'hevc_nvenc': 'H.265 NVENC (NVIDIA)',
        'h264_amf': 'H.264 AMF (AMD)',
        'hevc_amf': 'H.265 AMF (AMD)',
        'h264_qsv': 'H.264 QSV (Intel)',
        'hevc_qsv': 'H.265 QSV (Intel)',
    }
    
    @staticmethod
    def ensure_directories():
        """Создаёт необходимые директории, если их нет."""
        Config.LOGS_DIR.mkdir(exist_ok=True)
    
    @staticmethod
    def get_ffmpeg_path() -> str:
        """Возвращает путь к ffmpeg."""
        if Config.FFMPEG_PATH.exists():
            return str(Config.FFMPEG_PATH)
        # Если не найден в локальной папке, ищем в системном PATH
        return "ffmpeg"
    
    @staticmethod
    def get_ffprobe_path() -> str:
        """Возвращает путь к ffprobe."""
        if Config.FFPROBE_PATH.exists():
            return str(Config.FFPROBE_PATH)
        return "ffprobe"
