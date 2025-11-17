# ==== file: logger.py ====
"""
Модуль для логирования событий приложения.
Записывает логи в файл и предоставляет интерфейс для добавления сообщений.
"""

import logging
from datetime import datetime
from pathlib import Path
from PyQt6.QtCore import QObject, pyqtSignal
from config import Config


class AppLogger(QObject):
    """
    Класс для логирования событий приложения.
    Использует сигналы Qt для уведомления UI о новых сообщениях.
    """
    
    # Сигнал для отправки сообщения в UI
    log_message = pyqtSignal(str, str)  # (сообщение, уровень)
    
    def __init__(self):
        """Инициализация логгера."""
        super().__init__()
        
        # Создаём директорию для логов если её нет
        Config.ensure_directories()
        
        # Формируем имя файла лога с текущей датой
        log_filename = f"fkvlab_{datetime.now().strftime('%Y%m%d')}.log"
        log_path = Config.LOGS_DIR / log_filename
        
        # Настраиваем стандартный логгер Python
        self.logger = logging.getLogger('FKVideoLabPro')
        self.logger.setLevel(logging.DEBUG)
        
        # Форматтер для логов
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Обработчик для записи в файл
        file_handler = logging.FileHandler(log_path, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        self.logger.addHandler(file_handler)
        
        # Обработчик для вывода в консоль (для отладки)
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)
        
        self.info(f"Логгер инициализирован. Файл лога: {log_path}")
    
    def debug(self, message: str):
        """
        Записывает отладочное сообщение.
        
        Args:
            message: Текст сообщения
        """
        self.logger.debug(message)
        self.log_message.emit(message, 'DEBUG')
    
    def info(self, message: str):
        """
        Записывает информационное сообщение.
        
        Args:
            message: Текст сообщения
        """
        self.logger.info(message)
        self.log_message.emit(message, 'INFO')
    
    def warning(self, message: str):
        """
        Записывает предупреждение.
        
        Args:
            message: Текст сообщения
        """
        self.logger.warning(message)
        self.log_message.emit(message, 'WARNING')
    
    def error(self, message: str):
        """
        Записывает сообщение об ошибке.
        
        Args:
            message: Текст сообщения
        """
        self.logger.error(message)
        self.log_message.emit(message, 'ERROR')
    
    def critical(self, message: str):
        """
        Записывает критическую ошибку.
        
        Args:
            message: Текст сообщения
        """
        self.logger.critical(message)
        self.log_message.emit(message, 'CRITICAL')
