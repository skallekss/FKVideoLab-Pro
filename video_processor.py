# ==== file: video_processor.py ====
"""
Модуль обработки видео через ffmpeg.
Содержит класс VideoProcessor для формирования команд ffmpeg и обработки видео.
"""

import subprocess
import re
import os
from pathlib import Path
from typing import Dict, Any, Optional, Callable
from PyQt6.QtCore import QObject, pyqtSignal, QThread
from config import Config
from logger import AppLogger


class VideoProcessor(QObject):
    """
    Класс для обработки видео через ffmpeg.
    Формирует команды на основе настроек и запускает процесс обработки.
    """
    
    # Сигналы для обновления UI
    progress_updated = pyqtSignal(int)  # Прогресс в процентах
    processing_finished = pyqtSignal(bool, str)  # (успешно, сообщение)
    
    def __init__(self, logger: AppLogger):
        """
        Инициализация процессора видео.
        
        Args:
            logger: Объект логгера для записи событий
        """
        super().__init__()
        self.logger = logger
        self.process: Optional[subprocess.Popen] = None
        self.is_cancelled = False
    
    def check_gpu_encoder_available(self, encoder: str) -> bool:
        """
        Проверяет доступность GPU-энкодера.
        
        Args:
            encoder: Название энкодера (например, h264_nvenc)
            
        Returns:
            True если энкодер доступен, False иначе
        """
        try:
            ffmpeg_path = Config.get_ffmpeg_path()
            # Проверяем список доступных энкодеров
            result = subprocess.run(
                [ffmpeg_path, '-encoders'],
                capture_output=True,
                text=True,
                encoding='utf-8',
                errors='ignore'
            )
            return encoder in result.stdout
        except Exception as e:
            self.logger.error(f"Ошибка при проверке энкодера {encoder}: {e}")
            return False
    
    def get_video_duration(self, input_path: str) -> Optional[float]:
        """
        Получает длительность видео в секундах.
        
        Args:
            input_path: Путь к видеофайлу
            
        Returns:
            Длительность в секундах или None при ошибке
        """
        try:
            ffprobe_path = Config.get_ffprobe_path()
            result = subprocess.run(
                [
                    ffprobe_path,
                    '-v', 'error',
                    '-show_entries', 'format=duration',
                    '-of', 'default=noprint_wrappers=1:nokey=1',
                    input_path
                ],
                capture_output=True,
                text=True,
                encoding='utf-8'
            )
            if result.returncode == 0:
                return float(result.stdout.strip())
        except Exception as e:
            self.logger.error(f"Не удалось получить длительность видео: {e}")
        return None
    
    def build_ffmpeg_command(
        self,
        input_path: str,
        output_path: str,
        settings: Dict[str, Any]
    ) -> list:
        """
        Формирует команду ffmpeg на основе настроек.
        
        Args:
            input_path: Путь к входному файлу
            output_path: Путь к выходному файлу
            settings: Словарь с настройками обработки
            
        Returns:
            Список аргументов команды ffmpeg
        """
        ffmpeg_path = Config.get_ffmpeg_path()
        
        # Базовая команда
        cmd = [
            ffmpeg_path,
            '-i', input_path,
            '-y',  # Перезаписывать выходной файл без вопросов
        ]
        
        # Видеокодек
        codec = settings.get('codec', 'libx264')
        cmd.extend(['-c:v', codec])
        
        # Аудиокодек (копируем без перекодирования или используем AAC)
        cmd.extend(['-c:a', 'aac', '-b:a', '192k'])
        
        # Битрейт видео
        bitrate = settings.get('bitrate', '8M')
        cmd.extend(['-b:v', bitrate])
        
        # Разрешение
        resolution = settings.get('resolution', 'original')
        if resolution != 'original':
            # Для вертикального видео (например, TikTok)
            if 'x' in resolution and resolution.split('x')[0] < resolution.split('x')[1]:
                # Вертикальное: ширина меньше высоты
                cmd.extend(['-vf', f'scale={resolution}:force_original_aspect_ratio=decrease,pad={resolution}:(ow-iw)/2:(oh-ih)/2'])
            else:
                # Обычное горизонтальное
                cmd.extend(['-vf', f'scale={resolution}:force_original_aspect_ratio=decrease'])
        
        # FPS
        fps = settings.get('fps', 'original')
        if fps != 'original':
            cmd.extend(['-r', str(fps)])
        
        # Водяной знак
        if settings.get('watermark_enabled', False):
            watermark_path = settings.get('watermark_path', '')
            watermark_position = settings.get('watermark_position', 'top_right')
            
            if watermark_path and os.path.exists(watermark_path):
                # Определяем позицию водяного знака
                overlay_pos = {
                    'top_left': 'overlay=10:10',
                    'top_right': 'overlay=main_w-overlay_w-10:10',
                    'bottom_left': 'overlay=10:main_h-overlay_h-10',
                    'bottom_right': 'overlay=main_w-overlay_w-10:main_h-overlay_h-10',
                }
                
                # Если уже есть видеофильтр (для масштабирования), добавляем overlay
                overlay_filter = overlay_pos.get(watermark_position, 'overlay=main_w-overlay_w-10:10')
                
                # Проверяем, есть ли уже -vf в команде
                if '-vf' in cmd:
                    # Находим индекс -vf и добавляем overlay к существующему фильтру
                    vf_index = cmd.index('-vf')
                    existing_filter = cmd[vf_index + 1]
                    cmd[vf_index + 1] = f"movie={watermark_path}[wm];[in]{existing_filter}[scaled];[scaled][wm]{overlay_filter}[out]"
                    # Добавляем флаг для использования сложных фильтров
                    cmd[vf_index] = '-filter_complex'
                else:
                    # Просто добавляем overlay
                    cmd.extend(['-i', watermark_path])
                    cmd.extend(['-filter_complex', overlay_filter])
        
        # Настройки для GPU-энкодеров (если используется)
        if codec in Config.GPU_CODECS:
            cmd.extend(['-preset', 'fast'])
            # Для NVENC
            if 'nvenc' in codec:
                cmd.extend(['-rc:v', 'vbr'])
        else:
            # Настройки для CPU-энкодеров
            cmd.extend(['-preset', 'medium'])
            if codec == 'libx264':
                cmd.extend(['-crf', '23'])
            elif codec == 'libx265':
                cmd.extend(['-crf', '28'])
        
        # Выходной файл
        cmd.append(output_path)
        
        return cmd
    
    def process_video(
        self,
        input_path: str,
        output_path: str,
        settings: Dict[str, Any],
        progress_callback: Optional[Callable[[int], None]] = None
    ) -> tuple[bool, str]:
        """
        Обрабатывает видео с заданными настройками.
        
        Args:
            input_path: Путь к входному файлу
            output_path: Путь к выходному файлу
            settings: Словарь с настройками обработки
            progress_callback: Функция обратного вызова для обновления прогресса
            
        Returns:
            Кортеж (успешно, сообщение)
        """
        self.is_cancelled = False
        
        # Проверяем существование входного файла
        if not os.path.exists(input_path):
            error_msg = f"Входной файл не найден: {input_path}"
            self.logger.error(error_msg)
            return False, error_msg
        
        # Проверяем доступность GPU-энкодера если выбран режим GPU
        codec = settings.get('codec', 'libx264')
        if settings.get('mode') == 'gpu' and codec in Config.GPU_CODECS:
            if not self.check_gpu_encoder_available(codec):
                self.logger.warning(f"GPU-энкодер {codec} недоступен, переключаемся на CPU")
                settings['codec'] = 'libx264'
                settings['mode'] = 'cpu'
        
        # Создаём директорию для выходного файла если её нет
        output_dir = os.path.dirname(output_path)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
        
        # Получаем длительность видео для расчёта прогресса
        duration = self.get_video_duration(input_path)
        
        # Формируем команду ffmpeg
        cmd = self.build_ffmpeg_command(input_path, output_path, settings)
        
        # Логируем команду
        self.logger.info(f"Запуск ffmpeg: {' '.join(cmd)}")
        
        try:
            # Запускаем процесс ffmpeg
            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True,
                encoding='utf-8',
                errors='ignore',
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )
            
            # Читаем вывод ffmpeg для отслеживания прогресса
            current_progress = 0
            for line in self.process.stderr:
                # Проверяем, не была ли отменена обработка
                if self.is_cancelled:
                    self.process.terminate()
                    try:
                        self.process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        self.process.kill()
                    return False, "Обработка отменена пользователем"
                
                # Парсим прогресс из вывода ffmpeg
                # Ищем строки вида "time=00:01:23.45"
                time_match = re.search(r'time=(\d{2}):(\d{2}):(\d{2}\.\d{2})', line)
                if time_match and duration:
                    hours, minutes, seconds = time_match.groups()
                    current_time = int(hours) * 3600 + int(minutes) * 60 + float(seconds)
                    progress = min(int((current_time / duration) * 100), 99)
                    
                    # Обновляем прогресс только если он изменился
                    if progress > current_progress:
                        current_progress = progress
                        self.progress_updated.emit(progress)
                        if progress_callback:
                            progress_callback(progress)
            
            # Ждём завершения процесса
            self.process.wait()
            
            # Проверяем код возврата
            if self.process.returncode == 0:
                self.progress_updated.emit(100)
                if progress_callback:
                    progress_callback(100)
                success_msg = f"Видео успешно обработано: {output_path}"
                self.logger.info(success_msg)
                return True, success_msg
            else:
                error_msg = f"Ошибка обработки видео (код возврата: {self.process.returncode})"
                self.logger.error(error_msg)
                return False, error_msg
                
        except Exception as e:
            error_msg = f"Ошибка при обработке видео: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg
        finally:
            self.process = None
    
    def cancel_processing(self):
        """Отменяет текущую обработку видео."""
        self.is_cancelled = True
        if self.process and self.process.poll() is None:
            self.logger.info("Отмена обработки видео...")
            try:
                self.process.terminate()
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
            except Exception as e:
                self.logger.error(f"Ошибка при отмене обработки: {e}")


class ProcessingThread(QThread):
    """
    Поток для обработки видео в фоновом режиме.
    Предотвращает блокировку UI во время обработки.
    """
    
    progress_updated = pyqtSignal(int, int)  # (индекс задачи, прогресс)
    job_finished = pyqtSignal(int, bool, str)  # (индекс, успешно, сообщение)
    
    def __init__(
        self,
        processor: VideoProcessor,
        job_index: int,
        input_path: str,
        output_path: str,
        settings: Dict[str, Any]
    ):
        """
        Инициализация потока обработки.
        
        Args:
            processor: Объект VideoProcessor
            job_index: Индекс задачи в очереди
            input_path: Путь к входному файлу
            output_path: Путь к выходному файлу
            settings: Настройки обработки
        """
        super().__init__()
        self.processor = processor
        self.job_index = job_index
        self.input_path = input_path
        self.output_path = output_path
        self.settings = settings
    
    def run(self):
        """Запускает обработку видео в отдельном потоке."""
        # Подключаем обратный вызов для обновления прогресса
        def update_progress(progress: int):
            self.progress_updated.emit(self.job_index, progress)
        
        # Запускаем обработку
        success, message = self.processor.process_video(
            self.input_path,
            self.output_path,
            self.settings,
            progress_callback=update_progress
        )
        
        # Отправляем сигнал о завершении
        self.job_finished.emit(self.job_index, success, message)
