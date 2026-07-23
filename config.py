import os
from dotenv import load_dotenv

load_dotenv()

# Токен бота
TOKEN = os.getenv("DISCORD_TOKEN")

if not TOKEN:
    raise ValueError("❌ Токен не найден! Проверьте файл .env")

# Настройки
SETTINGS_FILE = "settings.json"
AUTO_DELETE_TIME = 30  # Секунд до автоматического удаления сообщений

# Настройки yt-dlp
YTDL_FORMAT_OPTIONS = {
    'format': 'bestaudio/best',
    'extractaudio': True,
    'audioformat': 'mp3',
    'outtmpl': '%(extractor)s-%(id)s-%(title)s.%(ext)s',
    'restrictfilenames': True,
    'noplaylist': True,
    'nocheckcertificate': True,
    'ignoreerrors': False,
    'logtostderr': False,
    'quiet': True,
    'no_warnings': True,
    'default_search': 'auto',
    'source_address': '0.0.0.0',
}

# Настройки FFmpeg
FFMPEG_OPTIONS = {
    'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
    'options': (
        '-vn '
        '-filter:a "volume=0.8" '
        '-ar 48000 '
        '-ac 2 '
        '-b:a 192k'
    ),
}