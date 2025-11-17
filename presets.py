# ==== file: presets.py ====
"""
Модуль с предустановленными пресетами для обработки видео.
Каждый пресет содержит готовый набор настроек для конкретной цели.
"""

from typing import Dict, Any


class Presets:
    """Класс с пресетами для обработки видео."""
    
    PRESETS: Dict[str, Dict[str, Any]] = {
        'custom': {
            'name': 'Кастомный',
            'description': 'Пользовательские настройки',
            'settings': {
                'format': 'mp4',
                'resolution': 'original',
                'fps': 'original',
                'bitrate': '8M',
                'mode': 'cpu',
                'codec': 'libx264',
            }
        },
        'youtube_1080p': {
            'name': 'YouTube 1080p 60fps',
            'description': 'Оптимальные настройки для YouTube в высоком качестве',
            'settings': {
                'format': 'mp4',
                'resolution': '1920x1080',
                'fps': '60',
                'bitrate': '12M',
                'mode': 'cpu',
                'codec': 'libx264',
            }
        },
        'tiktok_vertical': {
            'name': 'TikTok 1080p 30fps вертикальное',
            'description': 'Вертикальное видео для TikTok, Instagram Reels',
            'settings': {
                'format': 'mp4',
                'resolution': '1080x1920',  # Вертикальное
                'fps': '30',
                'bitrate': '8M',
                'mode': 'cpu',
                'codec': 'libx264',
            }
        },
        'space_saver': {
            'name': 'Экономия места',
            'description': 'Максимальное сжатие с приемлемым качеством (H.265)',
            'settings': {
                'format': 'mp4',
                'resolution': '1280x720',
                'fps': '30',
                'bitrate': '2M',
                'mode': 'cpu',
                'codec': 'libx265',
            }
        },
        'high_quality': {
            'name': 'Высокое качество',
            'description': 'Максимальное качество для архивного хранения',
            'settings': {
                'format': 'mkv',
                'resolution': 'original',
                'fps': 'original',
                'bitrate': '20M',
                'mode': 'cpu',
                'codec': 'libx264',
            }
        },
        'instagram_story': {
            'name': 'Instagram Stories',
            'description': 'Вертикальное видео для Instagram Stories',
            'settings': {
                'format': 'mp4',
                'resolution': '1080x1920',
                'fps': '30',
                'bitrate': '6M',
                'mode': 'cpu',
                'codec': 'libx264',
            }
        },
    }
    
    @staticmethod
    def get_preset(preset_key: str) -> Dict[str, Any]:
        """
        Возвращает настройки пресета по ключу.
        
        Args:
            preset_key: Ключ пресета
            
        Returns:
            Словарь с настройками пресета
        """
        return Presets.PRESETS.get(preset_key, Presets.PRESETS['custom'])
    
    @staticmethod
    def get_preset_names() -> list:
        """
        Возвращает список названий всех пресетов.
        
        Returns:
            Список названий пресетов
        """
        return [preset['name'] for preset in Presets.PRESETS.values()]
    
    @staticmethod
    def get_preset_key_by_name(name: str) -> str:
        """
        Возвращает ключ пресета по его названию.
        
        Args:
            name: Название пресета
            
        Returns:
            Ключ пресета или 'custom' если не найден
        """
        for key, preset in Presets.PRESETS.items():
            if preset['name'] == name:
                return key
        return 'custom'
