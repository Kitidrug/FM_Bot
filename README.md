# 🎵 Discord Radio Bot / Дискорд Радио Бот

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?style=for-the-badge&logo=python)
![Discord](https://img.shields.io/badge/Discord.py-2.3.2-blue?style=for-the-badge&logo=discord)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Active-success?style=for-the-badge)
![FFmpeg](https://img.shields.io/badge/FFmpeg-Required-007808?style=for-the-badge&logo=ffmpeg)

**[English](#english) | [Русский](#russian)**

</div>

---

<a id="english"></a>

## 📻 About the Bot

**Discord Radio Bot** is a multifunctional bot for listening to internet radio in Discord voice channels.

---
## ✨ Features

### 🎵 Core Features
- 🔊 **Internet radio playback** with streaming audio support
- 📋 **Selection from multiple radio stations** with a convenient menu
- 💾 **Individual volume** for each station (saved to `settings.json`)
- ⌨️ **Slash command support** (`/radio`) for easy control
- 📱 **Reaction-based control** (optional)
- 🔒 **Secure token storage** via `.env` file
- 🎚️ **High-quality audio** with FFmpeg optimizations

---

## 🎮 Commands

### Slash Commands (recommended)
Type `/` in Discord chat to use these:

| Command | Description | Example |
|---------|-------------|---------|
| `/radio play` | Play radio with station selection | `/radio play shanson` |
| `/radio stop` | Stop radio | `/radio stop` |
| `/radio volume` | Change volume for current station | `/radio volume 70` |
| `/radio info` | Current station info | `/radio info` |
| `/radio stations` | List all stations with volume | `/radio stations` |

### Prefix Commands (for compatibility)
| Command | Description | Example |
|---------|-------------|---------|
| `!join` | Join voice channel | `!join` |
| `!leave` | Leave voice channel | `!leave` |
| `!playradio` | Play radio | `!playradio` |
| `!playradio [name]` | Select specific station | `!playradio shanson` |
| `!stop` | Stop playback | `!stop` |
| `!volume [0-100]` | Change volume | `!volume 70` |
| `!stations` | List stations | `!stations` |
| `!current` | Current station | `!current` |
| `!help` | Help | `!help` |
| `!info` | Bot info | `!info` |

---

## 📻 Available Radio Stations

| Station | Command | Description |
|---------|---------|-------------|
| **Shanson** | `shanson` | Russian chanson |
| **Vesti FM** | `novosti` | News and radio |
| **Russkoye Radio** | `russkaya popsa` | Russian pop music |

---
## 💖 Support the Author

If you enjoy using this bot and want to support its continued development, you can buy me a coffee or become a patron:

<div align="center">

[![Boosty](https://img.shields.io/badge/Boosty-Sponsor-FF6B00?style=for-the-badge&logo=boosty&logoColor=white)](https://boosty.to/kitidrug)

</div>

Your support helps me:

| 🚀 **New Features** | 🐛 **Bug Fixes** | ⏰ **Faster Support** | 🎵 **24/7 Uptime** |
|---------------------|------------------|----------------------|--------------------|
| Add new radio stations and features | Fix bugs and improve stability | Provide faster responses | Keep the bot running around the clock |

---

### 💳 Donation Methods

<div align="center">

| Method | Link |
|--------|------|
| 🇷🇺 **Boosty** | [boosty.to/kitidrug](https://boosty.to/kitidrug) |


</div>

---

<div align="center">
  
*Every donation, no matter how small, helps keep the project alive and growing!* ❤️

</div>

## 📦 Installation
> **⚠️ Important:**  
> - **FFmpeg is mandatory** – the bot will not work without it.  
> - **Never hardcode your token** – use a `.env` file for securit
### 1. Clone the Repository
```bash
git clone https://github.com/Kitidrug/FM_Bot.git
cd FM_Bot
