# professional_bot_direct.py
import os
import asyncio
import yt_dlp
from shazamio import Shazam
from pydub import AudioSegment

from aiogram import Bot, Dispatcher, types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command

# ----------------- CONFIG -----------------
TOKEN = "8080590843:AAEvo9MygGH8RN1axbsnmzSIFzbaK_dxx0A"  # Bot token
FFMPEG_PATH = r"E:\ffmpeg-8.0-essentials_build\bin\ffmpeg.exe"
AudioSegment.converter = FFMPEG_PATH

DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()
CHAT_RESULTS = {}  # chat_id -> natijalar

# ----------------- HELPERS -----------------
async def download_audio_from_url(url: str, outname: str) -> str:
    outpath = os.path.join(DOWNLOAD_DIR, outname)
    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": os.path.join(DOWNLOAD_DIR, "%(id)s.%(ext)s"),
        "ffmpeg_location": FFMPEG_PATH,
        "quiet": True,
        "no_warnings": True,
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }],
    }

    def run_yt_dlp():
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            vid = info.get("id") or info.get("url")
            produced = os.path.join(DOWNLOAD_DIR, f"{vid}.mp3")
            if os.path.exists(produced):
                return produced
            mp3s = sorted(
                (os.path.join(DOWNLOAD_DIR, f) for f in os.listdir(DOWNLOAD_DIR) if f.lower().endswith(".mp3")),
                key=lambda p: os.path.getmtime(p), reverse=True
            )
            return mp3s[0] if mp3s else None

    path = await asyncio.to_thread(run_yt_dlp)
    if not path:
        raise FileNotFoundError("Audio topilmadi")
    return path

async def identify_with_shazam(filepath: str):
    shazam = Shazam()
    try:
        out = await shazam.recognize(filepath)
        track = out.get("track")
        if track:
            title = track.get("title") or "Noma'lum"
            artist = track.get("subtitle") or track.get("artist") or "Noma'lum"
            return str(title), str(artist)
    except Exception:
        return None, None
    return None, None

def search_youtube_via_yt_dlp(query: str, limit: int = 10):
    ydl_opts = {"quiet": True, "skip_download": True, "extract_flat": "in_playlist"}
    results = []
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(f"ytsearch{limit}:{query}", download=False)
        entries = info.get("entries") or []
        for i, e in enumerate(entries, start=1):
            title = e.get("title")
            duration = e.get("duration")
            views = e.get("view_count", 0)
            vid = e.get("id") or e.get("url")
            url = f"https://www.youtube.com/watch?v={vid}"
            dur_str = f"{int(duration)//60}:{int(duration)%60:02d}" if duration else "??:??"
            results.append({
                "index": i,
                "title": title,
                "duration": dur_str,
                "views": views,
                "url": url,
                "id": vid
            })
    return results

def build_results_text(query_display: str, results: list):
    lines = [f"🔍 Natijalar: {query_display}\n"]
    for r in results:
        t = r.get("title") or "Unknown"
        artist, title = ("Unknown", t)
        if " - " in t: artist, title = map(str.strip, t.split(" - ", 1))
        elif "–" in t: artist, title = map(str.strip, t.split("–", 1))
        v = r.get("views", 0)
        views_str = f"{v/1_000_000:.1f}M" if v>=1_000_000 else f"{v//1000}K" if v>=1000 else str(v)
        lines.append(f"{r['index']}. {artist} – {title} ⏱ {r['duration']} 👁 {views_str} 🎵128k")
    lines.append("\n@yourbot — video, rils, TikTok, Instagram yuklash!")
    return "\n".join(lines)

def make_inline_keyboard_for_results(results):
    """
    1–10 raqamlar 2 qatorda, har qator 5 ta
    Pastda maxsus tugmalar: ↩, ❌
    """
    keyboard = []

    # Natijalar tugmalari (1..10)
    row = []
    for r in results:
        row.append(InlineKeyboardButton(text=str(r['index']), callback_data=f"play:{r['index']}"))
        if len(row) >= 5:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)

    # Pastki maxsus tugmalar (faqat ↩ va ❌)
    special_row = [
        InlineKeyboardButton(text="↩", callback_data="back"),
        InlineKeyboardButton(text="❌", callback_data="cancel")
    ]
    keyboard.append(special_row)
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


# ----------------- HANDLERS -----------------
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer("Assalomu alaykum! Link yuboring (Instagram / TikTok / YouTube) va men musiqani aniqlayman 🎵")

@dp.message(F.text.startswith("http"))
async def receive_link(message: types.Message):
    chat_id = message.chat.id
    url = message.text.strip()
    msg = await message.answer("⏳ Yuklanmoqda, kuting...")
    try:
        audio_path = await download_audio_from_url(url, outname=f"{chat_id}.mp3")
        title, artist = await identify_with_shazam(audio_path)
        query = f"{title} {artist}" if title else url
        yt_res = await asyncio.to_thread(search_youtube_via_yt_dlp, query, 10)
        CHAT_RESULTS[chat_id] = {"results": yt_res}
        text = build_results_text(url, yt_res)
        keyboard = make_inline_keyboard_for_results(yt_res)
        await message.answer(text, reply_markup=keyboard)
    except Exception as e:
        await message.answer(f"❌ Xatolik: {str(e)}")
    finally:
        try: await msg.delete()
        except: pass

@dp.callback_query(F.data.startswith("play:"))
async def callback_play(callback: types.CallbackQuery):
    chat_id = callback.message.chat.id
    idx = int(callback.data.split(":")[1])
    info = CHAT_RESULTS.get(chat_id)
    if not info:
        await callback.answer("Natija topilmadi, avval link yuboring.", show_alert=True)
        return
    item = next((r for r in info["results"] if r["index"]==idx), None)
    if not item:
        await callback.answer("Tanlangan element topilmadi.", show_alert=True)
        return
    await callback.answer(f"🔄 {item['title']} yuklanmoqda...", show_alert=False)
    try:
        mp3_path = await download_audio_from_url(item["url"], outname=f"yt_{item['id']}.mp3")
        await callback.message.answer_audio(audio=FSInputFile(mp3_path), caption=f"{item['title']}")
        try: os.remove(mp3_path)
        except: pass
    except Exception as e:
        await callback.message.answer(f"❌ Yuklashda xatolik: {str(e)}")

# ----------------- RUN -----------------
async def main():
    await dp.start_polling(bot, skip_updates=True)

if __name__ == "__main__":
    asyncio.run(main())
