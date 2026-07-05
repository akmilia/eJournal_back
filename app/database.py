import asyncpg
from asyncpg import Pool
from app.config import settings

pool: Pool = None

async def connect_to_db():
    global pool
    pool = await asyncpg.create_pool(settings.DATABASE_URL, min_size=5, max_size=20)

async def close_db_connection():
    await pool.close()

async def get_pool() -> Pool:
    return pool

# Вспомогательные функции для работы с БД
async def fetch_one(query, *args):
    async with pool.acquire() as conn:
        return await conn.fetchrow(query, *args)

async def fetch_all(query, *args):
    async with pool.acquire() as conn:
        return await conn.fetch(query, *args)

async def execute(query, *args):
    async with pool.acquire() as conn:
        return await conn.execute(query, *args)

async def fetch_val(query, *args):
    async with pool.acquire() as conn:
        return await conn.fetchval(query, *args)