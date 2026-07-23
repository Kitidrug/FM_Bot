import discord
from discord.ext import commands
import asyncio
import os

from config import TOKEN
from radio_stations import DEFAULT_STATION
from volume_manager import load_volume_settings
from bot_commands import RadioCommands, setup_prefix_commands, init_commands  # ← Изменено


# ===== НАСТРОЙКИ БОТА =====
intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True

bot = commands.Bot(command_prefix="!", intents=intents)
bot.remove_command('help')

# ===== ЗАГРУЗКА НАСТРОЕК =====
volume_settings = load_volume_settings()
current_station = DEFAULT_STATION

if current_station not in volume_settings:
    volume_settings[current_station] = 50

# ===== ИНИЦИАЛИЗАЦИЯ КОМАНД =====
init_commands(bot, volume_settings)
bot.tree.add_command(RadioCommands())
setup_prefix_commands(bot)


# ===== ФУНКЦИИ АВТО-ВЫХОДА =====
check_task = None


async def check_voice_channel(voice_client):
    """Проверяет, есть ли кто-то в голосовом канале кроме бота"""
    if not voice_client or not voice_client.channel:
        return False
    channel = voice_client.channel
    members = [m for m in channel.members if not m.bot]
    return len(members) > 0


async def auto_leave_loop():
    """Фоновый цикл проверки голосовых каналов"""
    await bot.wait_until_ready()
    while not bot.is_closed():
        try:
            for guild in bot.guilds:
                voice_client = guild.voice_client
                if voice_client and voice_client.is_connected():
                    if not await check_voice_channel(voice_client):
                        if voice_client.is_playing():
                            voice_client.stop()
                        await voice_client.disconnect()
                        print(f"👋 Автоматически отключился из {voice_client.channel.name} (никого нет)")
        except Exception as e:
            print(f"❌ Ошибка в auto_leave_loop: {e}")
        await asyncio.sleep(10)


@bot.event
async def on_voice_state_update(member, before, after):
    """Срабатывает при изменении голосового статуса участника"""
    if member == bot.user:
        return

    for guild in bot.guilds:
        voice_client = guild.voice_client
        if not voice_client or not voice_client.is_connected():
            continue

        if before.channel == voice_client.channel or after.channel == voice_client.channel:
            await asyncio.sleep(2)
            if not await check_voice_channel(voice_client):
                if voice_client.is_playing():
                    voice_client.stop()
                await voice_client.disconnect()
                print(f"👋 Отключился из {voice_client.channel.name} (никого не осталось)")
                break


@bot.event
async def on_ready():
    print(f"✅ Бот {bot.user} запущен и готов!")

    global check_task
    if check_task is None:
        check_task = bot.loop.create_task(auto_leave_loop())
        print("✅ Запущена задача автоматического выхода из каналов")

    try:
        synced = await bot.tree.sync()
        print(f"✅ Синхронизировано {len(synced)} слэш-команд")
        for cmd in synced:
            print(f"   - /{cmd.name}")
        print(f"✅ Загружены настройки громкости для {len(volume_settings)} станций")
    except Exception as e:
        print(f"❌ Ошибка синхронизации: {e}")


# ===== ЗАПУСК =====
if __name__ == "__main__":
    bot.run(TOKEN)