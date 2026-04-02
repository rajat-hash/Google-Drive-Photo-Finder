import os
from dotenv import load_dotenv

load_dotenv()

# Database
# Set DATABASE_URL in .env or environment variables
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:YOUR_DB_PASSWORD@YOUR_SUPABASE_HOST:6543/postgres")

# Services
INDEX_SERVICE_URL = os.getenv("INDEX_SERVICE_URL", "http://localhost:5000")

# Server
PORT = int(os.getenv("PORT", 5001))
