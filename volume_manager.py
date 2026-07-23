import json
import os
from config import SETTINGS_FILE


def load_volume_settings():
    """Загружает настройки громкости из файла"""
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {}
    return {}


def save_volume_settings(settings):
    """Сохраняет настройки громкости в файл"""
    try:
        with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
            json.dump(settings, f, indent=4, ensure_ascii=False)
        return True
    except:
        return False


def get_station_volume(station_key, volume_settings):
    """Возвращает громкость для станции (от 0 до 1)"""
    if station_key in volume_settings:
        return volume_settings[station_key] / 100
    return 0.5  # По умолчанию 50%


def set_station_volume(station_key, volume_percent, volume_settings):
    """Устанавливает громкость для станции"""
    volume_settings[station_key] = max(0, min(100, volume_percent))
    save_volume_settings(volume_settings)
    return volume_settings