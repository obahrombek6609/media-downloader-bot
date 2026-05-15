import os
import re
import asyncio
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, filters,
)
import yt_dlp

BOT_TOKEN = "8473012734:AAGsAtAqTZW95Vuw69l7xUtaBNR1Zq3h9pw"

DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

def detect_platform(url):
    if re.search(r"(youtube\.com|youtu\.be)", url):
        return "youtube"
    elif re.search(r"(instagram\.com)", url):
        return "instagram"
    return "unknown"

async def start(update, context):
    await update.message.reply_text(
        "👋 Salom! YouTube yoki Instagram linkini yuboring!\n\n"
        "🎵 MP3 yoki 📹 MP4 formatda yuklab beraman!"
    )

async def handle_link(update, context):
    url = update.message.text.strip()
    platform = detect_platform(url)
    if platform == "unknown":
        await update.message.reply_text("❌ Faqat YouTube yoki Instagram linki yuboring!")
        return
    context.user_data["url"] = url
    keyboard = [[
        InlineKeyboardButton("🎵 Musiqa (MP3)", callback_data="audio"),
        InlineKeyboardButton("📹 Video (MP4)", callback_data="video"),
    ]]
    if platform == "youtube":
        keyboard.append([InlineKeyboardButton("📹 Video 720p", callback_data="video_720")])
    await update.message.reply_text(
        "Format tanlang:", reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def handle_callback(update, context):
    query = update.callback_query
    await query.answer()
    url = context.user_data.get("url")
    if not url:
        await query.edit_message_text("❌ Link topilmadi. Qaytadan yuboring.")
        return
    await query.edit_message_text("⏳ Yuklanmoqda...")
    try:
        file_path = await asyncio.get_event_loop().run_in_executor(None, download_media, url, query.data)
        chat_id = query.message.chat_id
        if query.data == "audio":
            await context.bot.send_audio(chat_id=chat_id, audio=open(file_path, "rb"), caption="🎵 Tayyor!")
        else:
            await context.bot.send_video(chat_id=chat_id, video=open(file_path, "rb"), caption="📹 Tayyor!", supports_streaming=True)
        os.remove(file_path)
        await query.message.delete()
    except Exception as e:
        await context.bot.send_message(chat_id=query.message.chat_id, text=f"❌ Xato: {str(e)[:200]}")

def download_media(url, choice):
    output_template = os.path.join(DOWNLOAD_DIR, "%(title).50s.%(ext)s")
    if choice == "audio":
        opts = {"format": "bestaudio/best", "outtmpl": output_template, "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}], "quiet": True}
    elif choice == "video_720":
        opts = {"format": "bestvideo[height<=720]+bestaudio/best", "outtmpl": output_template, "merge_output_format": "mp4", "quiet": True}
    else:
        opts = {"format": "bestvideo+bestaudio/best", "outtmpl": output_template, "merge_output_format": "mp4", "quiet": True}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)
        if choice == "audio":
            filename = os.path.splitext(filename)[0] + ".mp3"
    return filename

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_link))
    app.add_handler(CallbackQueryHandler(handle_callback))
    print("✅ Bot ishga tushdi!")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
