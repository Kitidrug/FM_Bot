import discord
from discord.ext import commands
from discord import app_commands
import yt_dlp
import asyncio
import os
import json
from dotenv import load_dotenv


load_dotenv()


TOKEN = os.getenv("DISCORD_TOKEN")

if not TOKEN:
    raise ValueError("❌ Токен не найден! Проверьте файл .env")


SETTINGS_FILE = "settings.json"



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



RADIO_STATIONS = {
    'шансон': {
        'url': 'http://chanson.hostingradio.ru:8041/chanson256.mp3',
        'name': 'Шансон',
        'description': 'Русский шансон'
    },
    'новости': {
        'url': 'http://icecast.vgtrk.cdnvideo.ru/vestifm_mp3_128kbps',
        'name': 'Вести FM',
        'description': 'Новости и радио'
    },
    'русская попса': {
        'url': 'https://rusradio.hostingradio.ru/rusradio128.mp3',
        'name': 'Русское Радио',
        'description': 'Русская поп-музыка'
    }
}

current_station = 'шансон'


volume_settings = load_volume_settings()


if current_station not in volume_settings:
    volume_settings[current_station] = 50


intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True
bot = commands.Bot(command_prefix="!", intents=intents)
bot.remove_command('help')


ytdl_format_options = {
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

ffmpeg_options = {
    'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
    'options': (
        '-vn '
        '-filter:a "volume=0.8" '
        '-ar 48000 '
        '-ac 2 '
        '-b:a 192k'
    ),
}

ytdl = yt_dlp.YoutubeDL(ytdl_format_options)



class YTDLSource(discord.PCMVolumeTransformer):
    def __init__(self, source, *, data, volume=0.5):
        super().__init__(source, volume)
        self.data = data
        self.title = data.get('title')
        self.url = data.get('url')

    @classmethod
    async def from_url(cls, url, *, loop=None, stream=False):
        loop = loop or asyncio.get_event_loop()
        data = await loop.run_in_executor(None, lambda: ytdl.extract_info(url, download=not stream))
        if 'entries' in data:
            data = data['entries'][0]
        filename = data['url'] if stream else ytdl.prepare_filename(data)
        return cls(discord.FFmpegPCMAudio(filename, **ffmpeg_options), data=data)



def get_station_volume(station_key):
    """Возвращает громкость для станции (от 0 до 1)"""
    if station_key in volume_settings:
        return volume_settings[station_key] / 100
    return 0.5  # По умолчанию 50%


def set_station_volume(station_key, volume_percent):
    """Устанавливает громкость для станции"""
    volume_settings[station_key] = max(0, min(100, volume_percent))
    save_volume_settings(volume_settings)



class RadioCommands(app_commands.Group):
    """Группа команд для управления радио"""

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
            await interaction.followup.send("❌ Вы должны быть в голосовом канале!")
            return

        if station:
            current_station = station.value

        if current_station not in RADIO_STATIONS:
            await interaction.followup.send("❌ Станция не найдена!")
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


            volume = get_station_volume(current_station)
            player.volume = volume

            interaction.guild.voice_client.play(player)

            volume_percent = int(volume * 100)
            await interaction.followup.send(f"🎵 Сейчас играет: **{name}** (🔊 {volume_percent}%)")
        except Exception as e:
            await interaction.followup.send(f"❌ Ошибка: {str(e)}")

    @app_commands.command(name="stop", description="Остановить радио")
    async def stop(self, interaction: discord.Interaction):
        """Остановить воспроизведение"""
        if interaction.guild.voice_client and interaction.guild.voice_client.is_playing():
            interaction.guild.voice_client.stop()
            await interaction.response.send_message("⏹️ Воспроизведение остановлено")
        else:
            await interaction.response.send_message("❌ Ничего не играет")

    @app_commands.command(name="volume", description="Изменить громкость для текущей станции")
    @app_commands.describe(level="Уровень громкости от 0 до 100")
    async def volume(self, interaction: discord.Interaction, level: int):
        """Изменить громкость для текущей станции (сохраняется)"""
        global current_station

        if not interaction.guild.voice_client:
            await interaction.response.send_message("❌ Бот не в голосовом канале")
            return

        if not 0 <= level <= 100:
            await interaction.response.send_message("❌ Уровень должен быть от 0 до 100")
            return


        set_station_volume(current_station, level)


        if interaction.guild.voice_client.source:
            interaction.guild.voice_client.source.volume = level / 100

        await interaction.response.send_message(
            f"🔊 Громкость для **{RADIO_STATIONS[current_station]['name']}** установлена на {level}% (сохранено)")

    @app_commands.command(name="info", description="Информация о текущей станции")
    async def info(self, interaction: discord.Interaction):
        """Показать информацию о текущей станции"""
        if current_station not in RADIO_STATIONS:
            await interaction.response.send_message("❌ Станция не выбрана")
            return

        station_data = RADIO_STATIONS[current_station]
        volume_percent = int(get_station_volume(current_station) * 100)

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

        await interaction.response.send_message(embed=embed)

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
            volume = int(get_station_volume(key) * 100)
            embed.add_field(
                name=f"**{data['name']}**{status}",
                value=f"`{key}` — {data['description']}\n🔊 Громкость: {volume}%",
                inline=False
            )

        embed.set_footer(text=f"Всего станций: {len(RADIO_STATIONS)}")
        await interaction.response.send_message(embed=embed)



bot.tree.add_command(RadioCommands(name="radio"))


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




@bot.command(name="join")
async def join(ctx):
    """Подключение к голосовому каналу"""
    if not ctx.author.voice:
        await ctx.send("❌ Вы должны быть в голосовом канале!")
        return
    channel = ctx.author.voice.channel
    if ctx.voice_client is not None:
        await ctx.voice_client.move_to(channel)
        await ctx.send(f"🔊 Перемещён в канал {channel.name}")
    else:
        await channel.connect()
        await ctx.send(f"🔊 Подключился к {channel.name}")


@bot.command(name="playradio")
async def playradio(ctx, station: str = None):
    """Запуск радио. Использование: !playradio [название станции]"""
    global current_station

    if station:
        station_lower = station.lower()
        if station_lower not in RADIO_STATIONS:
            stations_list = ', '.join(RADIO_STATIONS.keys())
            await ctx.send(f"❌ Станция '{station}' не найдена! Доступны: {stations_list}")
            return
        current_station = station_lower

    if current_station not in RADIO_STATIONS:
        await ctx.send("❌ Ошибка: станция не выбрана. Используйте `!stations` для списка")
        return

    if not ctx.voice_client:
        await ctx.invoke(join)

    if ctx.voice_client.is_playing():
        ctx.voice_client.stop()

    station_data = RADIO_STATIONS[current_station]
    url = station_data['url']
    name = station_data['name']

    try:
        player = await YTDLSource.from_url(url, loop=bot.loop, stream=True)


        volume = get_station_volume(current_station)
        player.volume = volume

        ctx.voice_client.play(player)
        volume_percent = int(volume * 100)
        await ctx.send(f"🎵 Сейчас играет: **{name}** (🔊 {volume_percent}%)")
    except Exception as e:
        await ctx.send(f"❌ Ошибка при воспроизведении: {str(e)}")


@bot.command(name="stop")
async def stop(ctx):
    """Остановка воспроизведения"""
    if ctx.voice_client and ctx.voice_client.is_playing():
        ctx.voice_client.stop()
        await ctx.send("⏹️ Воспроизведение остановлено")


@bot.command(name="leave")
async def leave(ctx):
    """Отключение бота от канала"""
    if ctx.voice_client:
        if ctx.voice_client.is_playing():
            ctx.voice_client.stop()
        await ctx.voice_client.disconnect()
        await ctx.send("👋 Бот отключился")


@bot.command(name="volume")
async def volume(ctx, level: int):
    """Изменение громкости для текущей станции (сохраняется)"""
    global current_station

    if not ctx.voice_client:
        await ctx.send("❌ Бот не в голосовом канале")
        return

    if not 0 <= level <= 100:
        await ctx.send("❌ Уровень громкости должен быть от 0 до 100")
        return

    set_station_volume(current_station, level)

    if ctx.voice_client.source:
        ctx.voice_client.source.volume = level / 100

    station_name = RADIO_STATIONS[current_station]['name']
    await ctx.send(f"🔊 Громкость для **{station_name}** установлена на {level}% (сохранено)")


@bot.command(name="stations")
async def list_stations(ctx):
    """Показать список доступных радиостанций с громкостью"""
    embed = discord.Embed(
        title="📻 Доступные радиостанции",
        description="Используйте `!playradio [название]` для выбора",
        color=discord.Color.blue()
    )

    for key, data in RADIO_STATIONS.items():
        status = " ▶️" if key == current_station else ""
        volume = int(get_station_volume(key) * 100)
        embed.add_field(
            name=f"**{data['name']}**{status}",
            value=f"`{key}` — {data['description']}\n🔊 Громкость: {volume}%",
            inline=False
        )

    embed.set_footer(text=f"Всего станций: {len(RADIO_STATIONS)}")
    await ctx.send(embed=embed)


@bot.command(name="current")
async def current_station_info(ctx):
    """Показать информацию о текущей станции"""
    if current_station not in RADIO_STATIONS:
        await ctx.send("❌ Текущая станция не выбрана. Используйте `!playradio [название]`")
        return

    station_data = RADIO_STATIONS[current_station]
    volume_percent = int(get_station_volume(current_station) * 100)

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

    await ctx.send(embed=embed)


@bot.command(name="help")
async def help_command(ctx):
    """Показать список всех команд бота"""
    embed = discord.Embed(
        title="🎵 Радио Бот - Список команд",
        description="Все доступные команды для управления ботом",
        color=discord.Color.blue()
    )
    if bot.user.avatar:
        embed.set_thumbnail(url=bot.user.avatar.url)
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
            "• При перезапуске бота настройки сохраняются"
        ),
        inline=False
    )

    await ctx.send(embed=embed)

@bot.command(name="info")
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

    embed.add_field(name="Сохранено настроек", value=len(volume_settings), inline=True)
    embed.add_field(name="Авто-выход", value="Включён (при пустом канале)", inline=True)
    embed.add_field(name="Версия", value="1.1.0", inline=True)
    embed.add_field(name="Разработчик", value="Kitidrug", inline=True)
    embed.set_footer(text=" Приятного прослушивания!")

    await ctx.send(embed=embed)

if __name__ == "__main__":
    bot.run(TOKEN)