# 📸 PhotoFinder

**AI-powered face search across Google Drive photos.** Upload a face image, and PhotoFinder finds all matching photos from a connected Google Drive folder — using face detection, vector embeddings, and similarity search.

## Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────────────┐
│  frontend_react │────▶│   api_gateway    │────▶│  face_search_service    │
│  (React + Vite) │     │  (FastAPI :5001) │     │  (FastAPI :5000)        │
│  :5173          │     │                  │     │  InsightFace + FAISS    │
└─────────────────┘     └───────┬──────────┘     └───────┬─────────────────┘
                                │                        │
                                │    ┌───────────────┐   │
                                └───▶│  PostgreSQL    │◀──┘
                                     │  (Supabase)    │
                                     └───────────────┘
                                            ▲
                                            │
                                     Google Drive API
```

### Services

| Service | Description |
|---------|-------------|
| [`face_search_service`](./face_search_service/) | Core ML engine — face detection (InsightFace buffalo_l), embedding generation, FAISS vector indexing, Google Drive integration |
| [`api_gateway`](./api_gateway/) | API Gateway — single entry point for frontends, proxies requests, enriches search results from DB |
| [`frontend_react`](./frontend_react/) | Modern React + Vite + TailwindCSS web interface |

## How It Works

1. **Index** — Provide a public Google Drive folder link → the service downloads thumbnails, detects faces, generates 512-D embeddings using InsightFace, clusters them by identity using FAISS cosine similarity, and stores metadata in PostgreSQL
2. **Search** — Upload a face photo → the service extracts the face embedding, searches the FAISS index for the closest match, identifies the person, and returns all photos containing that person

### Key Features
- 🔍 **Face Recognition** — InsightFace `buffalo_l` model with 512-D ArcFace embeddings
- ⚡ **Vector Search** — FAISS `IndexFlatIP` for cosine similarity matching
- 📐 **Pose Handling** — Adjustable thresholds for side profiles (high yaw) and rotation correction (roll)
- 📁 **Folder Scoping** — Each Drive folder gets its own isolated FAISS index
- 🖼️ **HEIC Support** — Handles iPhone photos via `pillow-heif`
- 🔄 **Multi-threaded Downloads** — Parallel thumbnail downloading (10 threads)

## Quick Start

### Prerequisites
- Python 3.10+
- Node.js 18+
- PostgreSQL database (Supabase recommended)
- Google Cloud API Key (with Drive API enabled)

### 1. Clone & Configure

```bash
git clone https://github.com/YOUR_USERNAME/PhotoFinder.git
cd PhotoFinder
cp .env.example .env
# Edit .env with your actual credentials
```

### 2. Start Face Search Service (Port 5000)

```bash
cd face_search_service
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
python app.py
```

### 3. Start API Gateway (Port 5001)

```bash
cd api_gateway
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

### 4. Start Frontend (Port 5173)

```bash
cd frontend_react
npm install
npm run dev
```

### 5. Open in Browser

Navigate to `http://localhost:5173`

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | ✅ | PostgreSQL connection string (Supabase) |
| `GOOGLE_API_KEY` | ✅ | Google Cloud API key with Drive API enabled |
| `INDEX_SERVICE_URL` | ❌ | Face search service URL (default: `http://localhost:5000`) |
| `PORT` | ❌ | API Gateway port (default: `5001`) |

## Database Schema

```
indexed_folders  ─┐
                   │
persons ──────────┤
  ├─ faces ───────┤──▶ photos
                   │
```

- **indexed_folders** — tracks which Drive folders have been indexed
- **persons** — unique person identities (`person_0`, `person_1`, ...)
- **photos** — Google Drive file metadata (ID, thumbnail URL, folder ID)
- **faces** — links a face detection to a person and photo (FAISS index position, bounding box, pose flag)

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Face Detection & Recognition | InsightFace (buffalo_l / ArcFace) |
| Vector Search | FAISS (IndexFlatIP) |
| Backend | FastAPI + Uvicorn |
| Database | PostgreSQL (Supabase) + SQLAlchemy |
| Frontend | React 19 + Vite + TailwindCSS |
| Image Processing | OpenCV + Pillow + pillow-heif |
| Drive Integration | Google Drive API v3 |

## License

MIT
