import asyncio
import logging
import os
import re
from aiogram import Bot, Dispatcher, types
import websockets
import aiosqlite
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
WS_CLIENTS = set()
DB_PATH = "bot.db"

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

if not TOKEN:
    logger.error("BOT_TOKEN not found in environment variables!")
    exit(1)

bot = Bot(token=TOKEN)
dp = Dispatcher()

# Regex for URL extraction
# Matches protocols, domains, and paths. Prepending https:// if protocol is missing is handled in normalize_url.
URL_PATTERN = re.compile(
    r'(?:(?:https?|ftp)://|www\.)?[\w\-\.]+\.[a-z]{2,}(?:/[\w\-\.\/?%&=]*)?',
    re.IGNORECASE
)

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS processed_messages (
                chat_id INTEGER,
                message_id INTEGER,
                PRIMARY KEY (chat_id, message_id)
            )
        """)
        await db.commit()
    logger.info("Database initialized")

async def is_processed(chat_id: int, message_id: int) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT 1 FROM processed_messages WHERE chat_id = ? AND message_id = ?",
            (chat_id, message_id)
        ) as cursor:
            row = await cursor.fetchone()
            return row is not None

async def mark_as_processed(chat_id: int, message_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO processed_messages (chat_id, message_id) VALUES (?, ?)",
            (chat_id, message_id)
        )
        await db.commit()

def normalize_url(url: str) -> str:
    url = url.strip()
    if not re.match(r'^(?:https?|ftp)://', url, re.IGNORECASE):
        return 'https://' + url
    return url

# обработка сообщений
@dp.message()
async def handle_message(message: types.Message):
    if not message.text:
        return

    chat_id = message.chat.id
    message_id = message.message_id

    if await is_processed(chat_id, message_id):
        logger.info(f"Message {message_id} in chat {chat_id} already processed, skipping.")
        return

    urls = URL_PATTERN.findall(message.text)
    
    if urls:
        for url in urls:
            normalized_url = normalize_url(url)
            logger.info(f"Extracted and normalized URL: {normalized_url}")
            
            # отправляем всем подключённым клиентам
            if WS_CLIENTS:
                # Use list() to avoid "Set size changed during iteration" if a client disconnects
                for ws in list(WS_CLIENTS):
                    try:
                        await ws.send(normalized_url)
                        logger.info(f"Sent to WS client: {normalized_url}")
                    except Exception as e:
                        logger.error(f"Error sending to WS client: {e}")

        await message.answer(f"Найдено и отправлено ссылок: {len(urls)}")
    else:
        # If no URLs found by regex, we still mark it as processed to avoid re-checking
        logger.info(f"No URLs found in message {message_id}")

    await mark_as_processed(chat_id, message_id)

# WebSocket сервер
async def ws_handler(websocket):
    WS_CLIENTS.add(websocket)
    logger.info(f"New WS client connected. Total clients: {len(WS_CLIENTS)}")
    try:
        async for _ in websocket:
            # We don't expect messages from clients, but we need to keep the connection open
            pass
    except websockets.exceptions.ConnectionClosed:
        pass
    finally:
        WS_CLIENTS.remove(websocket)
        logger.info(f"WS client disconnected. Total clients: {len(WS_CLIENTS)}")

async def main():
    await init_db()
    
    # Start WebSocket server
    # We use serve as a context manager to ensure it cleans up properly
    async with websockets.serve(ws_handler, "0.0.0.0", 8765):
        logger.info("WebSocket server started on ws://0.0.0.0:8765")
        
        # Start Telegram polling
        # drop_pending_updates=True ignores messages sent while the bot was offline
        logger.info("Starting Telegram bot polling...")
        await dp.start_polling(bot, drop_pending_updates=True)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped")
