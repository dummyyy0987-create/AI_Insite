import asyncio
import asyncpg

async def main():
    conn = await asyncpg.connect('postgresql://postgres:System%40123@localhost:5432/itsm_db')
    await conn.execute('DROP TABLE IF EXISTS cluster_feedback CASCADE;')
    await conn.execute('DROP TABLE IF EXISTS cluster_members CASCADE;')
    await conn.execute('DROP TABLE IF EXISTS clusters CASCADE;')
    await conn.close()
    print("Tables dropped.")

asyncio.run(main())
