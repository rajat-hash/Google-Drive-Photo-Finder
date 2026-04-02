# 🧠 Face Search Service

Core ML microservice that powers PhotoFinder. Handles face detection, embedding generation, FAISS vector indexing, person clustering, and Google Drive integration.

## Role in Architecture

```
API Gateway ──▶  Face Search Service (:5000)
                        │
                        ├──▶  Google Drive API (list & download images)
                        ├──▶  InsightFace (detect faces, extract embeddings)
                        ├──▶  FAISS (vector similarity search)
                        └──▶  PostgreSQL (store metadata)
```

This is the **brain** of PhotoFinder. It:
1. Lists images from a public Google Drive folder (recursively, including subfolders)
2. Downloads thumbnails in parallel (10 threads)
3. Detects faces using InsightFace `buffalo_l` model
4. Generates 512-D ArcFace embeddings
5. Clusters faces into person identities using cosine similarity
6. Stores everything in a PostgreSQL database with FAISS vector index

## API Endpoints

### `POST /index`

Index all faces in a Google Drive folder.

**Request Body (JSON):**
```json
{
  "drive_url": "https://drive.google.com/drive/folders/1abc...",
  "force_reindex": false
}
```

**Response:**
```json
{
  "message": "Indexing complete",
  "folder_id": "1abc...",
  "stats": {
    "total_images_in_drive": 150,
    "newly_processed": 150,
    "new_faces_found": 87,
    "total_indexed_faces": 87
  }
}
```

### `POST /search`

Identify a person from an uploaded face image.

**Request (multipart/form-data):**
| Field | Type | Description |
|-------|------|-------------|
| `image` | File | Face photo to identify |
| `drive_url` | String | Drive folder link (scopes the search to a specific index) |

**Response:**
```json
{
  "person_id": "person_5"
}
```

## Project Structure

```
face_search_service/
├── app.py                 # FastAPI application & route handlers
├── config.py              # All configuration (thresholds, paths, credentials)
├── database.py            # SQLAlchemy ORM models
├── indexing_service.py    # High-level orchestration (index folder, identify person)
├── face_pipeline.py       # InsightFace wrapper (detection, embedding, rotation correction)
├── index_manager.py       # FAISS index + identity assignment algorithm
├── drive_utils.py         # Google Drive API integration (list files recursively)
├── image_loader.py        # Parallel thumbnail downloader with EXIF rotation
├── storage.py             # FAISS index persistence (save/load to disk)
├── requirements.txt       # Python dependencies
├── request.http           # Sample HTTP requests for manual testing
├── data/
│   └── cache/             # FAISS index files (generated at runtime)
└── README.md              # This file
```

## File Details

### Core Pipeline

| File | Purpose |
|------|---------|
| `face_pipeline.py` | Wraps InsightFace `buffalo_l`. Detects faces, extracts 512-D ArcFace embeddings, handles pose (yaw for side profiles, roll for rotation correction). Re-runs detection on rotated images when significant roll is detected. |
| `index_manager.py` | Manages FAISS `IndexFlatIP` index. Identity assignment: searches top-1 nearest neighbor, applies threshold-based matching (high confidence, weak match, side profile), creates new person IDs when no match found. All operations scoped by folder ID. |
| `indexing_service.py` | Orchestrates the full pipeline: extract folder ID → check cache → list Drive files → filter already-indexed → download thumbnails → detect faces → index embeddings → save to DB and disk. Also handles the search flow. |

### Support Modules

| File | Purpose |
|------|---------|
| `drive_utils.py` | Google Drive API v3 integration. Recursively lists all images across folders using BFS traversal. Returns file IDs and thumbnail URLs. |
| `image_loader.py` | Multi-threaded thumbnail downloader (10 threads). Handles EXIF rotation, color space conversion (RGBA/grayscale → BGR), and HEIC support. |
| `storage.py` | Saves/loads FAISS indexes to/from disk as `.index` files, keyed by folder hash. |
| `database.py` | SQLAlchemy ORM models: `IndexedFolder`, `Person`, `Photo`, `Face` with relationships. |
| `config.py` | Centralized configuration: similarity thresholds, face size limits, pose thresholds, file paths, DB/API credentials. |

## Face Matching Algorithm

```
Input: New face embedding (512-D, L2-normalized)

1. Search FAISS index for Top-1 nearest neighbor (cosine similarity)
2. Apply threshold rules:
   ┌─────────────────────────────────────────────────────┐
   │  sim >= 0.6 (HIGH)         → Confident Match        │
   │  sim >= 0.4 (LOW)          → Weak Match (frontal)   │
   │  sim >= 0.2 (SIDE_PROFILE) → Match (high yaw only)  │
   │  sim < threshold           → New Person              │
   └─────────────────────────────────────────────────────┘
3. All matches are scoped by folder_id (no cross-folder collisions)
4. New persons get auto-incrementing IDs: person_0, person_1, ...
```

## Configuration

Key parameters in `config.py`:

| Parameter | Default | Description |
|-----------|---------|-------------|
| `FACE_SIM_THRESHOLD_HIGH` | `0.6` | Confident face match threshold |
| `FACE_SIM_THRESHOLD_LOW` | `0.4` | Weak match threshold (frontal faces) |
| `FACE_SIM_THRESHOLD_SIDE_PROFILE` | `0.2` | Side profile match threshold |
| `MIN_FACE_SIZE` | `40` | Minimum face bounding box size (px) |
| `EMBEDDING_DIM` | `512` | Embedding dimension (ArcFace) |
| `DETECTION_SIZE` | `(640, 640)` | Input size for face detector |
| `MAX_YAW_THRESHOLD` | `30.0°` | Faces turned more than this are "side profile" |
| `MIN_ROLL_THRESHOLD` | `20.0°` | Trigger rotation correction above this roll |
| `MAX_DOWNLOAD_THREADS` | `10` | Parallel download workers |

## Setup

```bash
cd face_search_service
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
```

### Environment Variables

Create a `.env` file in the **project root**:

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | ✅ | PostgreSQL connection string (Supabase) |
| `GOOGLE_API_KEY` | ✅ | Google Cloud API key with Drive API enabled |

### Run

```bash
python app.py
```

Server starts at `http://localhost:5000`

## Dependencies

- **fastapi** + **uvicorn** — ASGI web framework
- **insightface** (0.7.3) + **onnxruntime** (1.17.1) — Face detection & recognition
- **faiss-cpu** (1.8.0) — Vector similarity search
- **opencv-python** (4.9.0.80) — Image processing
- **numpy** (1.26.4) — Array operations
- **google-api-python-client** — Google Drive API
- **pillow** + **pillow-heif** — Image loading (JPEG, PNG, HEIC)
- **sqlalchemy** + **psycopg2-binary** — Database ORM
- **python-dotenv** — Environment variable loading
