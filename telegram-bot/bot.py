import os
import asyncio
import urllib.request
import base64
import re
import psutil
import docker
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

BOT_TOKEN = os.environ["BOT_TOKEN"]
ALLOWED_CHAT_ID = int(os.environ["CHAT_ID"])
KUMA_URL = os.getenv("KUMA_URL", "http://uptime-kuma:3001/metrics")
KUMA_USER = os.getenv("KUMA_USER", "")
KUMA_PASS = os.getenv("KUMA_PASS", "")

KEYBOARD = ReplyKeyboardMarkup(
    [["📊 Статус сервисов", "🖥 Ресурсы сервера"], ["🐳 Контейнеры Docker"]],
    resize_keyboard=True,
)


def is_authorized(update: Update) -> bool:
    return update.effective_chat and update.effective_chat.id == ALLOWED_CHAT_ID


def get_kuma_status() -> str:
    try:
        req = urllib.request.Request(KUMA_URL)
        if KUMA_USER and KUMA_PASS:
            creds = base64.b64encode(f"{KUMA_USER}:{KUMA_PASS}".encode()).decode()
            req.add_header("Authorization", f"Basic {creds}")
        with urllib.request.urlopen(req, timeout=5) as resp:
            text = resp.read().decode("utf-8")

        lines = []
        for line in text.splitlines():
            if line.startswith("monitor_status{"):
                name_match = re.search(r'monitor_name="([^"]+)"', line)
                val_match = re.search(r'\}\s+(\d+)', line)
                if name_match and val_match:
                    name = name_match.group(1)
                    status = int(val_match.group(1))
                    icon = "🟢" if status == 1 else ("🟡" if status == 2 else "🔴")
                    lines.append(f"{icon} *{name}*")

        if not lines:
            return "⚠️ Мониторы не найдены в Uptime Kuma."
        return "📊 *Статус сервисов (Uptime Kuma):*\n\n" + "\n".join(sorted(lines))
    except Exception as e:
        return f"❌ Ошибка опроса Uptime Kuma: `{e}`"


def get_system_stats() -> str:
    cpu = psutil.cpu_percent(interval=0.5)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    load1, load5, load15 = os.getloadavg()

    temp_str = ""
    try:
        temps = psutil.sensors_temperatures()
        for key in ("coretemp", "k10temp", "acpitz", "cpu_thermal"):
            if key in temps and temps[key]:
                temp_str = f"\n🌡 *Температура CPU:* `{temps[key][0].current:.1f}°C`"
                break
    except Exception:
        pass

    return (
        f"🖥 *Ресурсы сервера myhomelab:*\n\n"
        f"⚡ *CPU:* `{cpu}%` (LA: `{load1:.2f}, {load5:.2f}, {load15:.2f}`)\n"
        f"🧠 *RAM:* `{mem.used / 1024**3:.1f} / {mem.total / 1024**3:.1f} ГБ` (`{mem.percent}%`)\n"
        f"💾 *Диск (/):* `{disk.used / 1024**3:.1f} / {disk.total / 1024**3:.1f} ГБ` (`{disk.percent}%`)"
        f"{temp_str}"
    )


def get_docker_containers() -> str:
    try:
        client = docker.from_env()
        containers = client.containers.list(all=True)
        lines = []
        for c in sorted(containers, key=lambda x: x.name):
            icon = "🟢" if c.status == "running" else "🔴"
            lines.append(f"{icon} *{c.name}* — `{c.status}`")
        return "🐳 *Контейнеры Docker:*\n\n" + "\n".join(lines)
    except Exception as e:
        return f"❌ Ошибка чтения Docker: `{e}`"


async def watch_docker_events(app: Application):
    loop = asyncio.get_running_loop()

    def listen():
        client = docker.from_env()
        for event in client.events(decode=True):
            if event.get("Type") != "container":
                continue
            action = event.get("Action", "")
            attrs = event.get("Actor", {}).get("Attributes", {})
            name = attrs.get("name", "unknown")

            # Игнорируем самого бота, чтобы не зацикливаться при рестарте
            if name == "telegram-bot":
                continue

            msg = None
            if action == "die":
                exit_code = attrs.get("exitCode", "0")
                if exit_code != "0":
                    msg = f"🚨 *Аварийная остановка контейнера!*\nКонтейнер: `{name}`\nКод выхода: `{exit_code}`"
            elif action == "oom":
                msg = f"💥 *Нехватка памяти (OOM Kill)!*\nКонтейнер `{name}` был принудительно остановлен ядром."
            elif action == "health_status: unhealthy":
                msg = f"⚠️ *Сбой проверки здоровья (Unhealthy)!*\nКонтейнер: `{name}`"

            if msg:
                asyncio.run_coroutine_threadsafe(
                    app.bot.send_message(chat_id=ALLOWED_CHAT_ID, text=msg, parse_mode="Markdown"),
                    loop,
                )

    await asyncio.to_thread(listen)


async def post_init(app: Application):
    asyncio.create_task(watch_docker_events(app))


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_authorized(update):
        return
    text = update.message.text or ""
    if text == "/start":
        reply = "👋 Привет! Я бот мониторинга *MyHomeLab*.\nВыбери действие на клавиатуре ниже:"
    elif "Статус" in text or text == "/status":
        reply = get_kuma_status()
    elif "Ресурсы" in text or text == "/stats":
        reply = get_system_stats()
    elif "Контейнеры" in text or text == "/docker":
        reply = get_docker_containers()
    else:
        reply = "Используй кнопки меню ниже 👇"

    await update.message.reply_text(reply, parse_mode="Markdown", reply_markup=KEYBOARD)


def main():
    builder = Application.builder().token(BOT_TOKEN).post_init(post_init)
    proxy_url = os.getenv("PROXY_URL", "").strip()
    if proxy_url:
        builder = builder.proxy(proxy_url).get_updates_proxy(proxy_url)

    app = builder.build()
    app.add_handler(CommandHandler(["start", "status", "stats", "docker"], handle_message))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
