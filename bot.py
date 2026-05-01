import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from config import BOT_TOKEN, CHECK_INTERVAL
from database import init_db
from handlers import user
from parser import check_and_notify

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def main():
    await init_db()
    logger.info("База даних ініціалізована")

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher()
    dp.include_router(user.router)

    scheduler = AsyncIOScheduler()

    scheduler.add_job(
        check_and_notify,
        trigger="interval",
        seconds=CHECK_INTERVAL,
        args=[bot],
        max_instances=1
    )

    scheduler.start()
    logger.info(f"Планувальник запущено. Перевірка кожні {CHECK_INTERVAL} секунд")

    try:
        await dp.start_polling(bot)
    finally:
        scheduler.shutdown()
        logger.info("Планувальник зупинено")


if __name__ == "__main__":
    asyncio.run(main())