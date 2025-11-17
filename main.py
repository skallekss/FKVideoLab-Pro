# ==== file: main.py ====
"""
Главный модуль приложения FKVideoLab Pro.
Содержит класс MainWindow с графическим интерфейсом и основной логикой.
"""

import sys
import os
from pathlib import Path
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QTableWidget, QTableWidgetItem, QLabel, QComboBox,
    QLineEdit, QTextEdit, QFileDialog, QGroupBox, QCheckBox,
    QMessageBox, QHeaderView, QProgressBar, QSplitter
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont, QColor

from config import Config
from logger import AppLogger
from presets import Presets
from job_queue import Job, JobQueue, JobStatus
from video_processor import VideoProcessor, ProcessingThread


class MainWindow(QMainWindow):
    """Главное окно приложения FKVideoLab Pro."""
    
    def __init__(self):
        """Инициализация главного окна."""
        super().__init__()
        
        # Инициализация компонентов
        self.logger = AppLogger()
        self.job_queue = JobQueue()
        self.video_processor = VideoProcessor(self.logger)
        self.processing_thread = None
        self.current_settings = Config.DEFAULT_SETTINGS.copy()
        
        # Подключаем сигналы очереди задач
        self.job_queue.job_added.connect(self.on_job_added)
        self.job_queue.job_removed.connect(self.on_job_removed)
        self.job_queue.job_updated.connect(self.on_job_updated)
        self.job_queue.queue_cleared.connect(self.on_queue_cleared)
        
        # Подключаем сигналы логгера
        self.logger.log_message.connect(self.on_log_message)
        
        # Настройка окна
        self.setup_ui()
        self.apply_styles()
        
        # Центрируем окно
        self.center_window()
        
        self.logger.info("Приложение FKVideoLab Pro запущено")
    
    def setup_ui(self):
        """Настраивает пользовательский интерфейс."""
        self.setWindowTitle(f"{Config.APP_NAME} v{Config.APP_VERSION}")
        self.setMinimumSize(Config.WINDOW_MIN_WIDTH, Config.WINDOW_MIN_HEIGHT)
        self.resize(Config.WINDOW_WIDTH, Config.WINDOW_HEIGHT)
        
        # Центральный виджет
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Главный layout
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        
        # Заголовок
        title_label = QLabel("FKVideoLab Pro — пакетная обработка видео")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        main_layout.addWidget(title_label)
        
        # Панель управления
        control_panel = self.create_control_panel()
        main_layout.addWidget(control_panel)
        
        # Splitter для разделения таблицы задач и настроек
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Левая часть: таблица задач
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        # Таблица задач
        self.jobs_table = self.create_jobs_table()
        left_layout.addWidget(self.jobs_table)
        
        # Статистика
        self.stats_label = QLabel("Всего задач: 0 | В очереди: 0 | Завершено: 0 | Ошибок: 0")
        self.stats_label.setFont(QFont("Segoe UI", 9))
        left_layout.addWidget(self.stats_label)
        
        splitter.addWidget(left_panel)
        
        # Правая часть: настройки
        settings_panel = self.create_settings_panel()
        splitter.addWidget(settings_panel)
        
        # Устанавливаем пропорции splitter (70% таблица, 30% настройки)
        splitter.setStretchFactor(0, 7)
        splitter.setStretchFactor(1, 3)
        
        main_layout.addWidget(splitter, stretch=3)
        
        # Лог операций
        log_group = QGroupBox("Лог операций")
        log_layout = QVBoxLayout()
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(150)
        log_layout.addWidget(self.log_text)
        
        log_group.setLayout(log_layout)
        main_layout.addWidget(log_group, stretch=1)
    
    def create_control_panel(self) -> QWidget:
        """Создаёт панель управления с кнопками."""
        panel = QWidget()
        layout = QHBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Кнопки управления
        self.btn_add_files = QPushButton("➕ Добавить файлы")
        self.btn_add_files.clicked.connect(self.add_files)
        
        self.btn_remove_selected = QPushButton("➖ Удалить выбранное")
        self.btn_remove_selected.clicked.connect(self.remove_selected)
        
        self.btn_clear_list = QPushButton("🗑 Очистить список")
        self.btn_clear_list.clicked.connect(self.clear_list)
        
        self.btn_start_processing = QPushButton("▶ Запустить обработку")
        self.btn_start_processing.clicked.connect(self.start_processing)
        
        self.btn_stop_processing = QPushButton("⏹ Остановить")
        self.btn_stop_processing.clicked.connect(self.stop_processing)
        self.btn_stop_processing.setEnabled(False)
        
        # Добавляем кнопки в layout
        layout.addWidget(self.btn_add_files)
        layout.addWidget(self.btn_remove_selected)
        layout.addWidget(self.btn_clear_list)
        layout.addStretch()
        layout.addWidget(self.btn_start_processing)
        layout.addWidget(self.btn_stop_processing)
        
        return panel
    
    def create_jobs_table(self) -> QTableWidget:
        """Создаёт таблицу задач."""
        table = QTableWidget()
        table.setColumnCount(5)
        table.setHorizontalHeaderLabels([
            "Файл", "Формат", "Пресет", "Статус", "Прогресс"
        ])
        
        # Настройки таблицы
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setAlternatingRowColors(True)
        
        # Настройка ширины столбцов
        header = table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        table.setColumnWidth(4, 100)
        
        return table
    
    def create_settings_panel(self) -> QWidget:
        """Создаёт панель настроек обработки."""
        panel = QGroupBox("Настройки обработки")
        layout = QVBoxLayout()
        
        # Пресеты
        preset_layout = QHBoxLayout()
        preset_layout.addWidget(QLabel("Пресет:"))
        self.preset_combo = QComboBox()
        self.preset_combo.addItems(Presets.get_preset_names())
        self.preset_combo.currentTextChanged.connect(self.on_preset_changed)
        preset_layout.addWidget(self.preset_combo)
        layout.addLayout(preset_layout)
        
        # Целевая папка вывода
        output_layout = QHBoxLayout()
        output_layout.addWidget(QLabel("Папка вывода:"))
        self.output_folder_edit = QLineEdit()
        self.output_folder_edit.setPlaceholderText("Та же, что и исходный файл")
        output_layout.addWidget(self.output_folder_edit)
        
        self.btn_browse_output = QPushButton("📁")
        self.btn_browse_output.setMaximumWidth(40)
        self.btn_browse_output.clicked.connect(self.browse_output_folder)
        output_layout.addWidget(self.btn_browse_output)
        layout.addLayout(output_layout)
        
        # Формат
        format_layout = QHBoxLayout()
        format_layout.addWidget(QLabel("Формат:"))
        self.format_combo = QComboBox()
        self.format_combo.addItems(Config.SUPPORTED_FORMATS)
        self.format_combo.currentTextChanged.connect(self.update_settings_from_ui)
        format_layout.addWidget(self.format_combo)
        layout.addLayout(format_layout)
        
        # Разрешение
        resolution_layout = QHBoxLayout()
        resolution_layout.addWidget(QLabel("Разрешение:"))
        self.resolution_combo = QComboBox()
        self.resolution_combo.addItems(Config.RESOLUTIONS.values())
        self.resolution_combo.currentTextChanged.connect(self.update_settings_from_ui)
        resolution_layout.addWidget(self.resolution_combo)
        layout.addLayout(resolution_layout)
        
        # FPS
        fps_layout = QHBoxLayout()
        fps_layout.addWidget(QLabel("FPS:"))
        self.fps_combo = QComboBox()
        self.fps_combo.addItems(Config.FPS_OPTIONS.values())
        self.fps_combo.currentTextChanged.connect(self.update_settings_from_ui)
        fps_layout.addWidget(self.fps_combo)
        layout.addLayout(fps_layout)
        
        # Битрейт
        bitrate_layout = QHBoxLayout()
        bitrate_layout.addWidget(QLabel("Битрейт:"))
        self.bitrate_edit = QLineEdit("8M")
        self.bitrate_edit.setPlaceholderText("8M или 4000k")
        self.bitrate_edit.textChanged.connect(self.update_settings_from_ui)
        bitrate_layout.addWidget(self.bitrate_edit)
        layout.addLayout(bitrate_layout)
        
        # Режим: CPU/GPU
        mode_layout = QHBoxLayout()
        mode_layout.addWidget(QLabel("Режим:"))
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["CPU", "GPU"])
        self.mode_combo.currentTextChanged.connect(self.on_mode_changed)
        mode_layout.addWidget(self.mode_combo)
        layout.addLayout(mode_layout)
        
        # Кодек
        codec_layout = QHBoxLayout()
        codec_layout.addWidget(QLabel("Кодек:"))
        self.codec_combo = QComboBox()
        self.update_codec_list('cpu')
        self.codec_combo.currentTextChanged.connect(self.update_settings_from_ui)
        codec_layout.addWidget(self.codec_combo)
        layout.addLayout(codec_layout)
        
        # Водяной знак
        self.watermark_check = QCheckBox("Добавить водяной знак")
        self.watermark_check.stateChanged.connect(self.on_watermark_toggled)
        layout.addWidget(self.watermark_check)
        
        watermark_layout = QVBoxLayout()
        
        # Файл водяного знака
        watermark_file_layout = QHBoxLayout()
        self.watermark_file_edit = QLineEdit()
        self.watermark_file_edit.setPlaceholderText("Выберите PNG файл...")
        self.watermark_file_edit.setEnabled(False)
        watermark_file_layout.addWidget(self.watermark_file_edit)
        
        self.btn_browse_watermark = QPushButton("📁")
        self.btn_browse_watermark.setMaximumWidth(40)
        self.btn_browse_watermark.setEnabled(False)
        self.btn_browse_watermark.clicked.connect(self.browse_watermark)
        watermark_file_layout.addWidget(self.btn_browse_watermark)
        watermark_layout.addLayout(watermark_file_layout)
        
        # Позиция водяного знака
        watermark_pos_layout = QHBoxLayout()
        watermark_pos_layout.addWidget(QLabel("Позиция:"))
        self.watermark_pos_combo = QComboBox()
        self.watermark_pos_combo.addItems(Config.WATERMARK_POSITIONS.values())
        self.watermark_pos_combo.setEnabled(False)
        self.watermark_pos_combo.currentTextChanged.connect(self.update_settings_from_ui)
        watermark_pos_layout.addWidget(self.watermark_pos_combo)
        watermark_layout.addLayout(watermark_pos_layout)
        
        layout.addLayout(watermark_layout)
        
        layout.addStretch()
        panel.setLayout(layout)
        
        return panel
    
    def apply_styles(self):
        """Применяет стили к приложению."""
        colors = Config.COLORS
        
        # Общие стили приложения
        self.setStyleSheet(f"""
            QMainWindow {{
                background-color: {colors['background']};
            }}
            
            QWidget {{
                background-color: {colors['background']};
                color: {colors['text']};
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 10pt;
            }}
            
            QGroupBox {{
                background-color: {colors['panel']};
                border: 1px solid {colors['border']};
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 10px;
                font-weight: bold;
            }}
            
            QGroupBox::title {{
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 5px 10px;
                color: {colors['text']};
            }}
            
            QPushButton {{
                background-color: {colors['panel_light']};
                color: {colors['text']};
                border: 1px solid {colors['border']};
                border-radius: 5px;
                padding: 8px 16px;
                min-height: 25px;
                font-weight: 500;
            }}
            
            QPushButton:hover {{
                background-color: {colors['accent']};
                border-color: {colors['accent']};
            }}
            
            QPushButton:pressed {{
                background-color: {colors['accent_hover']};
            }}
            
            QPushButton:disabled {{
                background-color: {colors['panel']};
                color: {colors['text_secondary']};
                border-color: {colors['border']};
            }}
            
            QTableWidget {{
                background-color: {colors['panel']};
                alternate-background-color: {colors['panel_light']};
                gridline-color: {colors['border']};
                border: 1px solid {colors['border']};
                border-radius: 5px;
            }}
            
            QTableWidget::item {{
                padding: 5px;
            }}
            
            QTableWidget::item:selected {{
                background-color: {colors['accent']};
            }}
            
            QHeaderView::section {{
                background-color: {colors['panel_light']};
                color: {colors['text']};
                padding: 8px;
                border: none;
                border-bottom: 2px solid {colors['accent']};
                font-weight: bold;
            }}
            
            QComboBox {{
                background-color: {colors['panel_light']};
                color: {colors['text']};
                border: 1px solid {colors['border']};
                border-radius: 4px;
                padding: 5px;
                min-height: 25px;
            }}
            
            QComboBox:hover {{
                border-color: {colors['accent']};
            }}
            
            QComboBox::drop-down {{
                border: none;
                width: 20px;
            }}
            
            QComboBox::down-arrow {{
                image: none;
                border-left: 4px solid transparent;
                border-right: 4px solid transparent;
                border-top: 6px solid {colors['text']};
                margin-right: 5px;
            }}
            
            QComboBox QAbstractItemView {{
                background-color: {colors['panel']};
                color: {colors['text']};
                selection-background-color: {colors['accent']};
                border: 1px solid {colors['border']};
            }}
            
            QLineEdit {{
                background-color: {colors['panel_light']};
                color: {colors['text']};
                border: 1px solid {colors['border']};
                border-radius: 4px;
                padding: 5px;
                min-height: 25px;
            }}
            
            QLineEdit:focus {{
                border-color: {colors['accent']};
            }}
            
            QTextEdit {{
                background-color: {colors['panel']};
                color: {colors['text']};
                border: 1px solid {colors['border']};
                border-radius: 5px;
                padding: 5px;
            }}
            
            QCheckBox {{
                spacing: 8px;
            }}
            
            QCheckBox::indicator {{
                width: 18px;
                height: 18px;
                border: 2px solid {colors['border']};
                border-radius: 3px;
                background-color: {colors['panel_light']};
            }}
            
            QCheckBox::indicator:checked {{
                background-color: {colors['accent']};
                border-color: {colors['accent']};
            }}
            
            QCheckBox::indicator:hover {{
                border-color: {colors['accent']};
            }}
            
            QProgressBar {{
                border: 1px solid {colors['border']};
                border-radius: 3px;
                text-align: center;
                background-color: {colors['panel']};
                color: {colors['text']};
            }}
            
            QProgressBar::chunk {{
                background-color: {colors['success']};
                border-radius: 2px;
            }}
            
            QLabel {{
                background-color: transparent;
            }}
            
            QSplitter::handle {{
                background-color: {colors['border']};
                width: 2px;
            }}
        """)
    
    def center_window(self):
        """Центрирует окно на экране."""
        screen = QApplication.primaryScreen().geometry()
        window_geometry = self.frameGeometry()
        center_point = screen.center()
        window_geometry.moveCenter(center_point)
        self.move(window_geometry.topLeft())
    
    # === Обработчики событий ===
    
    def add_files(self):
        """Открывает диалог выбора файлов и добавляет их в очередь."""
        file_dialog = QFileDialog(self)
        file_dialog.setFileMode(QFileDialog.FileMode.ExistingFiles)
        file_dialog.setNameFilter("Видеофайлы (*.mp4 *.mov *.mkv *.avi *.webm *.flv *.m4v)")
        
        if file_dialog.exec():
            files = file_dialog.selectedFiles()
            for file_path in files:
                self.add_job_to_queue(file_path)
            
            self.logger.info(f"Добавлено файлов: {len(files)}")
    
    def add_job_to_queue(self, input_path: str):
        """
        Добавляет задачу в очередь.
        
        Args:
            input_path: Путь к входному файлу
        """
        # Формируем путь к выходному файлу
        input_file = Path(input_path)
        output_folder = self.output_folder_edit.text() or str(input_file.parent)
        output_format = self.current_settings['format']
        output_name = f"{input_file.stem}{Config.OUTPUT_SUFFIX}.{output_format}"
        output_path = os.path.join(output_folder, output_name)
        
        # Получаем текущий пресет
        preset_name = self.preset_combo.currentText()
        
        # Создаём задачу
        job = Job(
            input_path=input_path,
            output_path=output_path,
            settings=self.current_settings.copy(),
            preset_name=preset_name
        )
        
        # Добавляем в очередь
        self.job_queue.add_job(job)
    
    def remove_selected(self):
        """Удаляет выбранные задачи из очереди."""
        selected_rows = set(item.row() for item in self.jobs_table.selectedItems())
        
        # Удаляем в обратном порядке, чтобы индексы не сбивались
        for row in sorted(selected_rows, reverse=True):
            if self.job_queue.remove_job(row):
                self.jobs_table.removeRow(row)
        
        self.update_statistics()
    
    def clear_list(self):
        """Очищает список задач."""
        reply = QMessageBox.question(
            self,
            "Подтверждение",
            "Очистить весь список задач?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.job_queue.clear_queue()
    
    def start_processing(self):
        """Запускает обработку задач из очереди."""
        queued_jobs = self.job_queue.get_queued_jobs()
        
        if not queued_jobs:
            QMessageBox.information(
                self,
                "Информация",
                "Нет задач в очереди для обработки"
            )
            return
        
        # Отключаем кнопки управления
        self.btn_start_processing.setEnabled(False)
        self.btn_stop_processing.setEnabled(True)
        self.btn_add_files.setEnabled(False)
        
        self.logger.info(f"Начата обработка {len(queued_jobs)} задач(и)")
        
        # Запускаем обработку первой задачи
        self.process_next_job()
    
    def process_next_job(self):
        """Обрабатывает следующую задачу из очереди."""
        queued_jobs = self.job_queue.get_queued_jobs()
        
        if not queued_jobs:
            # Все задачи обработаны
            self.on_all_jobs_finished()
            return
        
        # Берём первую задачу из очереди
        job_index, job = queued_jobs[0]
        
        # Обновляем статус на "В обработке"
        self.job_queue.update_job(job_index, status=JobStatus.PROCESSING, progress=0)
        
        self.logger.info(f"Обработка файла: {job.input_path}")
        
        # Создаём и запускаем поток обработки
        self.processing_thread = ProcessingThread(
            self.video_processor,
            job_index,
            job.input_path,
            job.output_path,
            job.settings
        )
        
        # Подключаем сигналы
        self.processing_thread.progress_updated.connect(self.on_progress_updated)
        self.processing_thread.job_finished.connect(self.on_job_finished)
        
        # Запускаем поток
        self.processing_thread.start()
    
    def stop_processing(self):
        """Останавливает текущую обработку."""
        reply = QMessageBox.question(
            self,
            "Подтверждение",
            "Остановить обработку?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.logger.info("Остановка обработки...")
            
            # Отменяем текущую обработку
            self.video_processor.cancel_processing()
            
            # Ждём завершения потока
            if self.processing_thread:
                self.processing_thread.wait()
            
            # Восстанавливаем кнопки
            self.btn_start_processing.setEnabled(True)
            self.btn_stop_processing.setEnabled(False)
            self.btn_add_files.setEnabled(True)
    
    def browse_output_folder(self):
        """Открывает диалог выбора папки вывода."""
        folder = QFileDialog.getExistingDirectory(self, "Выберите папку для сохранения")
        if folder:
            self.output_folder_edit.setText(folder)
    
    def browse_watermark(self):
        """Открывает диалог выбора файла водяного знака."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите файл водяного знака",
            "",
            "PNG файлы (*.png)"
        )
        if file_path:
            self.watermark_file_edit.setText(file_path)
            self.current_settings['watermark_path'] = file_path
    
    def on_preset_changed(self, preset_name: str):
        """
        Обработчик изменения пресета.
        
        Args:
            preset_name: Название выбранного пресета
        """
        # Получаем настройки пресета
        preset_key = Presets.get_preset_key_by_name(preset_name)
        preset = Presets.get_preset(preset_key)
        settings = preset['settings']
        
        # Обновляем UI
        self.format_combo.setCurrentText(settings['format'])
        
        # Разрешение
        resolution_value = Config.RESOLUTIONS.get(settings['resolution'], 'Оригинал')
        self.resolution_combo.setCurrentText(resolution_value)
        
        # FPS
        fps_value = Config.FPS_OPTIONS.get(str(settings['fps']), 'Оригинал')
        self.fps_combo.setCurrentText(fps_value)
        
        # Битрейт
        self.bitrate_edit.setText(settings['bitrate'])
        
        # Режим
        self.mode_combo.setCurrentText(settings['mode'].upper())
        
        # Включаем/отключаем возможность редактирования
        is_custom = preset_key == 'custom'
        self.format_combo.setEnabled(is_custom)
        self.resolution_combo.setEnabled(is_custom)
        self.fps_combo.setEnabled(is_custom)
        self.bitrate_edit.setEnabled(is_custom)
        self.mode_combo.setEnabled(is_custom)
        self.codec_combo.setEnabled(is_custom)
        
        self.update_settings_from_ui()
        
        self.logger.info(f"Выбран пресет: {preset_name}")
    
    def on_mode_changed(self, mode: str):
        """
        Обработчик изменения режима CPU/GPU.
        
        Args:
            mode: Выбранный режим (CPU или GPU)
        """
        mode_lower = mode.lower()
        self.update_codec_list(mode_lower)
        self.update_settings_from_ui()
    
    def update_codec_list(self, mode: str):
        """
        Обновляет список доступных кодеков в зависимости от режима.
        
        Args:
            mode: Режим (cpu или gpu)
        """
        self.codec_combo.clear()
        
        if mode == 'cpu':
            self.codec_combo.addItems(Config.CPU_CODECS.values())
            self.codec_combo.setCurrentIndex(0)
        else:
            # Для GPU добавляем и CPU кодеки на случай недоступности GPU
            all_codecs = list(Config.GPU_CODECS.values()) + list(Config.CPU_CODECS.values())
            self.codec_combo.addItems(all_codecs)
            self.codec_combo.setCurrentIndex(0)
    
    def on_watermark_toggled(self, state):
        """
        Обработчик включения/выключения водяного знака.
        
        Args:
            state: Состояние чекбокса
        """
        enabled = state == Qt.CheckState.Checked.value
        self.watermark_file_edit.setEnabled(enabled)
        self.btn_browse_watermark.setEnabled(enabled)
        self.watermark_pos_combo.setEnabled(enabled)
        self.current_settings['watermark_enabled'] = enabled
    
    def update_settings_from_ui(self):
        """Обновляет текущие настройки на основе значений в UI."""
        # Формат
        self.current_settings['format'] = self.format_combo.currentText()
        
        # Разрешение
        resolution_text = self.resolution_combo.currentText()
        resolution_key = [k for k, v in Config.RESOLUTIONS.items() if v == resolution_text][0]
        self.current_settings['resolution'] = resolution_key
        
        # FPS
        fps_text = self.fps_combo.currentText()
        fps_key = [k for k, v in Config.FPS_OPTIONS.items() if v == fps_text][0]
        self.current_settings['fps'] = fps_key
        
        # Битрейт
        self.current_settings['bitrate'] = self.bitrate_edit.text() or '8M'
        
        # Режим
        self.current_settings['mode'] = self.mode_combo.currentText().lower()
        
        # Кодек
        codec_text = self.codec_combo.currentText()
        # Находим ключ кодека по его значению
        all_codecs = {**Config.CPU_CODECS, **Config.GPU_CODECS}
        codec_key = [k for k, v in all_codecs.items() if v == codec_text]
        if codec_key:
            self.current_settings['codec'] = codec_key[0]
        
        # Водяной знак
        if self.watermark_check.isChecked():
            watermark_pos_text = self.watermark_pos_combo.currentText()
            watermark_pos_key = [k for k, v in Config.WATERMARK_POSITIONS.items() if v == watermark_pos_text][0]
            self.current_settings['watermark_position'] = watermark_pos_key
    
    # === Обработчики сигналов ===
    
    def on_job_added(self, index: int):
        """
        Обработчик добавления задачи в очередь.
        
        Args:
            index: Индекс добавленной задачи
        """
        job = self.job_queue.get_job(index)
        if not job:
            return
        
        # Добавляем строку в таблицу
        row = self.jobs_table.rowCount()
        self.jobs_table.insertRow(row)
        
        # Заполняем ячейки
        self.jobs_table.setItem(row, 0, QTableWidgetItem(job.input_path))
        self.jobs_table.setItem(row, 1, QTableWidgetItem(job.get_output_format().upper()))
        self.jobs_table.setItem(row, 2, QTableWidgetItem(job.preset_name))
        self.jobs_table.setItem(row, 3, QTableWidgetItem(job.status.value))
        self.jobs_table.setItem(row, 4, QTableWidgetItem(f"{job.progress}%"))
        
        # Подсвечиваем статус
        self.update_job_status_color(row, job.status)
        
        self.update_statistics()
    
    def on_job_removed(self, index: int):
        """
        Обработчик удаления задачи из очереди.
        
        Args:
            index: Индекс удалённой задачи
        """
        if index < self.jobs_table.rowCount():
            self.jobs_table.removeRow(index)
        self.update_statistics()
    
    def on_job_updated(self, index: int):
        """
        Обработчик обновления задачи.
        
        Args:
            index: Индекс обновлённой задачи
        """
        job = self.job_queue.get_job(index)
        if not job or index >= self.jobs_table.rowCount():
            return
        
        # Обновляем статус и прогресс
        self.jobs_table.setItem(index, 3, QTableWidgetItem(job.status.value))
        self.jobs_table.setItem(index, 4, QTableWidgetItem(f"{job.progress}%"))
        
        # Обновляем цвет статуса
        self.update_job_status_color(index, job.status)
        
        self.update_statistics()
    
    def on_queue_cleared(self):
        """Обработчик очистки очереди."""
        self.jobs_table.setRowCount(0)
        self.update_statistics()
        self.logger.info("Очередь задач очищена")
    
    def on_progress_updated(self, job_index: int, progress: int):
        """
        Обработчик обновления прогресса задачи.
        
        Args:
            job_index: Индекс задачи
            progress: Прогресс в процентах
        """
        self.job_queue.update_job(job_index, progress=progress)
    
    def on_job_finished(self, job_index: int, success: bool, message: str):
        """
        Обработчик завершения обработки задачи.
        
        Args:
            job_index: Индекс задачи
            success: Успешность обработки
            message: Сообщение о результате
        """
        # Обновляем статус задачи
        if success:
            self.job_queue.update_job(job_index, status=JobStatus.COMPLETED, progress=100)
            self.logger.info(message)
        else:
            self.job_queue.update_job(job_index, status=JobStatus.ERROR, error_message=message)
            self.logger.error(message)
        
        # Запускаем обработку следующей задачи
        QTimer.singleShot(100, self.process_next_job)
    
    def on_all_jobs_finished(self):
        """Обработчик завершения всех задач."""
        self.btn_start_processing.setEnabled(True)
        self.btn_stop_processing.setEnabled(False)
        self.btn_add_files.setEnabled(True)
        
        stats = self.job_queue.get_statistics()
        self.logger.info(
            f"Обработка завершена. Успешно: {stats['completed']}, Ошибок: {stats['error']}"
        )
        
        QMessageBox.information(
            self,
            "Обработка завершена",
            f"Обработка всех задач завершена.\n\n"
            f"Успешно: {stats['completed']}\n"
            f"Ошибок: {stats['error']}"
        )
    
    def on_log_message(self, message: str, level: str):
        """
        Обработчик нового сообщения в лог.
        
        Args:
            message: Текст сообщения
            level: Уровень сообщения (INFO, WARNING, ERROR и т.д.)
        """
        # Определяем цвет для разных уровней
        color_map = {
            'DEBUG': Config.COLORS['text_secondary'],
            'INFO': Config.COLORS['text'],
            'WARNING': Config.COLORS['warning'],
            'ERROR': Config.COLORS['error'],
            'CRITICAL': Config.COLORS['error'],
        }
        
        color = color_map.get(level, Config.COLORS['text'])
        
        # Добавляем сообщение в лог с цветом
        self.log_text.append(f'<span style="color: {color};">[{level}] {message}</span>')
        
        # Прокручиваем вниз
        self.log_text.verticalScrollBar().setValue(
            self.log_text.verticalScrollBar().maximum()
        )
    
    def update_job_status_color(self, row: int, status: JobStatus):
        """
        Обновляет цвет статуса задачи в таблице.
        
        Args:
            row: Номер строки
            status: Статус задачи
        """
        status_item = self.jobs_table.item(row, 3)
        if not status_item:
            return
        
        # Определяем цвет для статуса
        if status == JobStatus.QUEUED:
            color = QColor(Config.COLORS['text_secondary'])
        elif status == JobStatus.PROCESSING:
            color = QColor(Config.COLORS['accent'])
        elif status == JobStatus.COMPLETED:
            color = QColor(Config.COLORS['success'])
        elif status == JobStatus.ERROR:
            color = QColor(Config.COLORS['error'])
        else:
            color = QColor(Config.COLORS['text'])
        
        status_item.setForeground(color)
    
    def update_statistics(self):
        """Обновляет статистику задач."""
        stats = self.job_queue.get_statistics()
        self.stats_label.setText(
            f"Всего задач: {stats['total']} | "
            f"В очереди: {stats['queued']} | "
            f"Завершено: {stats['completed']} | "
            f"Ошибок: {stats['error']}"
        )


def main():
    """Точка входа в приложение."""
    app = QApplication(sys.argv)
    
    # Устанавливаем название приложения
    app.setApplicationName(Config.APP_NAME)
    app.setApplicationVersion(Config.APP_VERSION)
    
    # Создаём и показываем главное окно
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
