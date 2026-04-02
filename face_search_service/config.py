import os
from dotenv import load_dotenv

load_dotenv()

# Face Analysis Config
FACE_SIM_THRESHOLD_HIGH = 0.6 # Confident match
FACE_SIM_THRESHOLD_LOW = 0.4  # Weak match range start
FACE_SIM_THRESHOLD_SIDE_PROFILE = 0.2 # Lower threshold for high-yaw (side) faces
MIN_FACE_SIZE = 40
EMBEDDING_DIM = 512
DETECTION_SIZE = (640, 640)

# Pose Filtering (Degrees)
MAX_YAW_THRESHOLD = 30.0   # If face is turned more than this, it is "High Yaw"
MIN_ROLL_THRESHOLD = 20.0  # If roll > this, attempt rotation correction

# Vector Search Config
INDEX_TYPE = "IndexFlatIP" # Inner Product (Cosine Similarity on normalized vectors)

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
CACHE_DIR = os.path.join(DATA_DIR, "cache")
UNIQUE_FACES_DIR = os.path.join(DATA_DIR, "unique_faces")

# Database
# Set DATABASE_URL in .env or environment variables
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:YOUR_DB_PASSWORD@YOUR_SUPABASE_HOST:6543/postgres")

# Google Drive Config
# Set GOOGLE_API_KEY in .env or environment variables
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "YOUR_GOOGLE_API_KEY")
MAX_DOWNLOAD_THREADS = 10
