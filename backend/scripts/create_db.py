import asyncio
import asyncpg
import sys
import os

# Add current directory to path so we can import app
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.config import get_settings

async def create_database():
    settings = get_settings()
    # Parse the DATABASE_URL to get connection info for the 'postgres' default database
    # Assuming the format postgresql+asyncpg://user:pass@host:port/dbname
    url = settings.DATABASE_URL.replace("+asyncpg", "")
    base_url = url.rsplit("/", 1)[0] + "/postgres"
    
    print(f"Connecting to {base_url} to create itsm_db...")
    try:
        conn = await asyncpg.connect(base_url)
        await conn.execute('CREATE DATABASE itsm_db')
        await conn.close()
        print("Database itsm_db created successfully.")
    except Exception as e:
        if "already exists" in str(e):
            print("Database itsm_db already exists.")
        else:
            print(f"Error creating database: {e}")

if __name__ == "__main__":
    asyncio.run(create_database())
