import discord
from discord.ext import commands
from discord import app_commands
import asyncio
from config import AUTO_DELETE_TIME
from radio_stations import RADIO_STATIONS, DEFAULT_STATION
from volume_manager import get_station_volume, set_station_volume
from audio_player import YTDLSource

# Глобальные переменные (будут установлены в main.py)
bot = None
volume_settings = {}
current_station = DEFAULT_STATION


def init_commands(bot_instance, volume_settings_instance):
    """Инициализация команд с передачей зависимостей"""
    global bot, volume_settings
    bot = bot_instance
    volume_settings = volume_settings_instance


async def send_and_delete(ctx_or_interaction, content=None, embed=None, delete_after=AUTO_DELETE_TIME):
    """Отправляет сообщение и автоматически удаляет его через указанное время"""
    try:
        if content is None and embed is None:
            return None

        if hasattr(ctx_or_interaction, 'send'):  # Это ctx (обычная команда)
            message = await ctx_or_interaction.send(content=content, embed=embed)
        elif hasattr(ctx_or_interaction, 'followup'):  # Это interaction (слэш-команда)
            if content and embed:
                message = await ctx_or_interaction.followup.send(content=content, embed=embed)
            elif content:
                message = await ctx_or_interaction.followup.send(content=content)
            elif embed:
                message = await ctx_or_interaction.followup.send(embed=embed)
            else:
                return None
        else:
            return None

        if delete_after > 0:
            await message.delete(delay=delete_after)
            return message
    except Exception as e:
        print(f"❌ Ошибка при отправке/удалении сообщения: {e}")
        return None


# ===== СЛЭШ-КОМАНДЫ =====

class RadioCommands(app_commands.Group):
    """Группа команд для управления радио"""

    def __init__(self):
        super().__init__(name="radio", description="Управление радио")

    @app_commands.command(name="play", description="Включить радио")
    @app_commands.describe(station="Выберите радиостанцию")
    @app_commands.choices(station=[
        app_commands.Choice(name="Шансон", value="шансон"),
        app_commands.Choice(name="Вести FM", value="новости"),
        app_commands.Choice(name="Русское Радио", value="русская попса"),
    ])
    async def play(self, interaction: discord.Interaction, station: app_commands.Choice[str] = None):
        """Включить радиостанцию"""
        global current_station

        await interaction.response.defer()

        if not interaction.user.voice:
            await send_and_delete(interaction, "❌ Вы должны быть в голосовом канале!")
            return

        if station:
            current_station = station.value

        if current_station not in RADIO_STATIONS:
            await send_and_delete(interaction, "❌ Станция не найдена!")
            return

        channel = interaction.user.voice.channel
        voice_client = interaction.guild.voice_client

        if voice_client is None:
            await channel.connect()
        elif voice_client.channel != channel:
            await voice_client.move_to(channel)

        if interaction.guild.voice_client.is_playing():
            interaction.guild.voice_client.stop()

        station_data = RADIO_STATIONS[current_station]
        url = station_data['url']
        name = station_data['name']

        try:
            player = await YTDLSource.from_url(url, loop=bot.loop, stream=True)
            volume = get_station_volume(current_station, volume_settings)
            player.volume = volume
            interaction.guild.voice_client.play(player)
            volume_percent = int(volume * 100)
            await send_and_delete(interaction, f"🎵 Сейчас играет: **{name}** (🔊 {volume_percent}%)")
        except Exception as e:
            await send_and_delete(interaction, f"❌ Ошибка: {str(e)}")

    @app_commands.command(name="stop", description="Остановить радио")
    async def stop(self, interaction: discord.Interaction):
        """Остановить воспроизведение"""
        if interaction.guild.voice_client and interaction.guild.voice_client.is_playing():
            interaction.guild.voice_client.stop()
            await send_and_delete(interaction, "⏹️ Воспроизведение остановлено")
        else:
            await send_and_delete(interaction, "❌ Ничего не играет")

    @app_commands.command(name="volume", description="Изменить громкость для текущей станции")
    @app_commands.describe(level="Уровень громкости от 0 до 100")
    async def volume(self, interaction: discord.Interaction, level: int):
        """Изменить громкость для текущей станции (сохраняется)"""
        global current_station, volume_settings

        if not interaction.guild.voice_client:
            await send_and_delete(interaction, "❌ Бот не в голосовом канале")
            return

        if not 0 <= level <= 100:
            await send_and_delete(interaction, "❌ Уровень должен быть от 0 до 100")
            return

        volume_settings = set_station_volume(current_station, level, volume_settings)

        if interaction.guild.voice_client.source:
            interaction.guild.voice_client.source.volume = level / 100

        await send_and_delete(
            interaction,
            f"🔊 Громкость для **{RADIO_STATIONS[current_station]['name']}** установлена на {level}% (сохранено)"
        )

    @app_commands.command(name="info", description="Информация о текущей станции")
    async def info(self, interaction: discord.Interaction):
        """Показать информацию о текущей станции"""
        if current_station not in RADIO_STATIONS:
            await send_and_delete(interaction, "❌ Станция не выбрана")
            return

        station_data = RADIO_STATIONS[current_station]
        volume_percent = int(get_station_volume(current_station, volume_settings) * 100)

        embed = discord.Embed(
            title="🎵 Текущая радиостанция",
            color=discord.Color.green()
        )
        embed.add_field(name="📻 Название", value=station_data['name'], inline=True)
        embed.add_field(name="📝 Описание", value=station_data['description'], inline=True)
        embed.add_field(
            name="🔊 Статус",
            value="▶️ Играет" if interaction.guild.voice_client and interaction.guild.voice_client.is_playing() else "⏹️ Остановлено",
            inline=True
        )
        embed.add_field(name="🔊 Громкость", value=f"{volume_percent}%", inline=True)
        embed.add_field(name="🔗 URL", value=station_data['url'], inline=False)

        await send_and_delete(interaction, embed=embed)

    @app_commands.command(name="stations", description="Список всех радиостанций с громкостью")
    async def stations(self, interaction: discord.Interaction):
        """Показать список всех станций с их громкостью"""
        embed = discord.Embed(
            title="📻 Доступные радиостанции",
            description="Используйте `/radio play` для выбора",
            color=discord.Color.blue()
        )

        for key, data in RADIO_STATIONS.items():
            status = " ▶️" if key == current_station else ""
            volume = int(get_station_volume(key, volume_settings) * 100)
            embed.add_field(
                name=f"**{data['name']}**{status}",
                value=f"`{key}` — {data['description']}\n🔊 Громкость: {volume}%",
                inline=False
            )

        embed.set_footer(text=f"Всего станций: {len(RADIO_STATIONS)}")
        await send_and_delete(interaction, embed=embed)


# ===== ОБЫЧНЫЕ КОМАНДЫ =====

def setup_prefix_commands(bot_instance):
    """Настройка обычных команд"""

    @bot_instance.command(name="join")
    async def join(ctx):
        """Подключение к голосовому каналу"""
        if not ctx.author.voice:
            await send_and_delete(ctx, "❌ Вы должны быть в голосовом канале!")
            return
        channel = ctx.author.voice.channel
        if ctx.voice_client is not None:
            await ctx.voice_client.move_to(channel)
            await send_and_delete(ctx, f"🔊 Перемещён в канал {channel.name}")
        else:
            await channel.connect()
            await send_and_delete(ctx, f"🔊 Подключился к {channel.name}")

    @bot_instance.command(name="playradio")
    async def playradio(ctx, station: str = None):
        """Запуск радио. Использование: !playradio [название станции]"""
        global current_station

        if station:
            station_lower = station.lower()
            if station_lower not in RADIO_STATIONS:
                stations_list = ', '.join(RADIO_STATIONS.keys())
                await send_and_delete(ctx, f"❌ Станция '{station}' не найдена! Доступны: {stations_list}")
                return
            current_station = station_lower

        if current_station not in RADIO_STATIONS:
            await send_and_delete(ctx, "❌ Ошибка: станция не выбрана. Используйте `!stations` для списка")
            return

        if not ctx.voice_client:
            await ctx.invoke(join)

        if ctx.voice_client.is_playing():
            ctx.voice_client.stop()

        station_data = RADIO_STATIONS[current_station]
        url = station_data['url']
        name = station_data['name']

        try:
            player = await YTDLSource.from_url(url, loop=bot_instance.loop, stream=True)
            volume = get_station_volume(current_station, volume_settings)
            player.volume = volume
            ctx.voice_client.play(player)
            volume_percent = int(volume * 100)
            await send_and_delete(ctx, f"🎵 Сейчас играет: **{name}** (🔊 {volume_percent}%)")
        except Exception as e:
            await send_and_delete(ctx, f"❌ Ошибка при воспроизведении: {str(e)}")

    @bot_instance.command(name="stop")
    async def stop(ctx):
        """Остановка воспроизведения"""
        if ctx.voice_client and ctx.voice_client.is_playing():
            ctx.voice_client.stop()
            await send_and_delete(ctx, "⏹️ Воспроизведение остановлено")

    @bot_instance.command(name="leave")
    async def leave(ctx):
        """Отключение бота от канала"""
        if ctx.voice_client:
            if ctx.voice_client.is_playing():
                ctx.voice_client.stop()
            await ctx.voice_client.disconnect()
            await send_and_delete(ctx, "👋 Бот отключился")

    @bot_instance.command(name="volume")
    async def volume(ctx, level: int):
        """Изменение громкости для текущей станции (сохраняется)"""
        global current_station, volume_settings

        if not ctx.voice_client:
            await send_and_delete(ctx, "❌ Бот не в голосовом канале")
            return

        if not 0 <= level <= 100:
            await send_and_delete(ctx, "❌ Уровень громкости должен быть от 0 до 100")
            return

        volume_settings = set_station_volume(current_station, level, volume_settings)

        if ctx.voice_client.source:
            ctx.voice_client.source.volume = level / 100

        station_name = RADIO_STATIONS[current_station]['name']
        await send_and_delete(ctx, f"🔊 Громкость для **{station_name}** установлена на {level}% (сохранено)")

    @bot_instance.command(name="stations")
    async def list_stations(ctx):
        """Показать список доступных радиостанций с громкостью"""
        embed = discord.Embed(
            title="📻 Доступные радиостанции",
            description="Используйте `!playradio [название]` для выбора",
            color=discord.Color.blue()
        )

        for key, data in RADIO_STATIONS.items():
            status = " ▶️" if key == current_station else ""
            volume = int(get_station_volume(key, volume_settings) * 100)
            embed.add_field(
                name=f"**{data['name']}**{status}",
                value=f"`{key}` — {data['description']}\n🔊 Громкость: {volume}%",
                inline=False
            )

        embed.set_footer(text=f"Всего станций: {len(RADIO_STATIONS)}")
        await send_and_delete(ctx, embed=embed)

    @bot_instance.command(name="current")
    async def current_station_info(ctx):
        """Показать информацию о текущей станции"""
        if current_station not in RADIO_STATIONS:
            await send_and_delete(ctx, "❌ Текущая станция не выбрана. Используйте `!playradio [название]`")
            return

        station_data = RADIO_STATIONS[current_station]
        volume_percent = int(get_station_volume(current_station, volume_settings) * 100)

        embed = discord.Embed(
            title="🎵 Текущая радиостанция",
            color=discord.Color.green()
        )
        embed.add_field(name="📻 Название", value=station_data['name'], inline=True)
        embed.add_field(name="📝 Описание", value=station_data['description'], inline=True)
        embed.add_field(name="🔊 Статус",
                        value="▶️ Играет" if ctx.voice_client and ctx.voice_client.is_playing() else "⏹️ Остановлено",
                        inline=True)
        embed.add_field(name="🔊 Громкость", value=f"{volume_percent}%", inline=True)
        embed.add_field(name="🔗 URL", value=station_data['url'], inline=False)
        embed.set_footer(text=f"Команда: !playradio {current_station}")

        await send_and_delete(ctx, embed=embed)

    @bot_instance.command(name="help")
    async def help_command(ctx):
        """Показать список всех команд бота"""
        embed = discord.Embed(
            title="🎵 Радио Бот - Список команд",
            description="Все доступные команды для управления ботом",
            color=discord.Color.blue()
        )
        if bot_instance.user.avatar:
            embed.set_thumbnail(url=bot_instance.user.avatar.url)
        embed.set_footer(text="Используйте / или ! перед названием команды")

        embed.add_field(
            name="📻 **Слэш-команды**",
            value=(
                "`/radio play` - Включить радио\n"
                "`/radio stop` - Остановить радио\n"
                "`/radio volume` - Изменить громкость (сохраняется)\n"
                "`/radio info` - Текущая станция\n"
                "`/radio stations` - Список станций с громкостью"
            ),
            inline=False
        )

        embed.add_field(
            name="🔊 **Обычные команды**",
            value=(
                "`!join` - Подключиться к каналу\n"
                "`!leave` - Отключиться от канала\n"
                "`!playradio` - Включить текущую станцию\n"
                "`!playradio [название]` - Выбрать станцию\n"
                "`!stop` - Остановить\n"
                "`!volume [0-100]` - Громкость (сохраняется)\n"
                "`!stations` - Список станций\n"
                "`!current` - Текущая станция"
            ),
            inline=False
        )

        embed.add_field(
            name="💾 **Особенности**",
            value=(
                "• Громкость сохраняется **для каждой станции отдельно**\n"
                "• Настройки хранятся в файле `settings.json`\n"
                "• При перезапуске бота настройки сохраняются\n"
                "• Сообщения бота автоматически удаляются через 30 секунд"
            ),
            inline=False
        )

        await send_and_delete(ctx, embed=embed)

    @bot_instance.command(name="info")
    async def info_command(ctx):
        """Информация о боте"""
        embed = discord.Embed(
            title="ℹ️ Информация о боте",
            color=discord.Color.gold()
        )
        embed.add_field(name="📻 Доступно станций", value=len(RADIO_STATIONS), inline=True)
        embed.add_field(name="🔊 В голосовом канале",
                        value="✅ Да" if ctx.voice_client and ctx.voice_client.is_connected() else "❌ Нет", inline=True)

        if current_station and current_station in RADIO_STATIONS:
            embed.add_field(name="🎵 Текущая станция", value=RADIO_STATIONS[current_station]['name'], inline=True)
        else:
            embed.add_field(name="🎵 Текущая станция", value="Не выбрано", inline=True)

        embed.add_field(name="💾 Сохранено настроек", value=len(volume_settings), inline=True)
        embed.add_field(name="🤖 Авто-выход", value="Включён (при пустом канале)", inline=True)
        embed.add_field(name="⏰ Авто-удаление", value=f"{AUTO_DELETE_TIME} сек", inline=True)
        embed.add_field(name="📝 Версия", value="1.2.0", inline=True)
        embed.add_field(name="👤 Разработчик", value="Kitidrug", inline=True)
        embed.set_footer(text="🎶 Приятного прослушивания!")

        await send_and_delete(ctx, embed=embed)