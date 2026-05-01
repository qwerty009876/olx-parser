import aiosqlite
from config import DB_PATH


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS subscriptions (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id  INTEGER NOT NULL,
                query    TEXT    NOT NULL,
                active   INTEGER DEFAULT 1
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS sent_ads (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                ad_url  TEXT NOT NULL UNIQUE,
                user_id INTEGER NOT NULL
            )
        """)

        await db.commit()

async def add_subscription(user_id: int, query: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO subscriptions (user_id, query) VALUES (?, ?)",
            (user_id, query)
        )
        await db.commit()


async def get_subscriptions(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM subscriptions WHERE user_id=? AND active=1",
            (user_id,)
        )
        return await cursor.fetchall()


async def get_all_active_subscriptions():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM subscriptions WHERE active=1"
        )
        return await cursor.fetchall()


async def delete_subscription(sub_id: int, user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "DELETE FROM subscriptions WHERE id=? AND user_id=?",
            (sub_id, user_id)
        )
        await db.commit()


async def is_ad_sent(ad_url: str, user_id: int) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT id FROM sent_ads WHERE ad_url=? AND user_id=?",
            (ad_url, user_id)
        )
        return await cursor.fetchone() is not None


async def mark_ad_sent(ad_url: str, user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            await db.execute(
                "INSERT INTO sent_ads (ad_url, user_id) VALUES (?, ?)",
                (ad_url, user_id)
            )
            await db.commit()
        except Exception:
            pass