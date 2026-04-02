# 🔀 API Gateway

Central entry point for all frontend clients. Routes requests to the appropriate microservices and enriches responses with database queries.

## Role in Architecture

```
Frontend(s)  ──▶  API Gateway (:5001)  ──▶  Face Search Service (:5000)
                        │
                        └──▶  PostgreSQL (Supabase)
```

The gateway serves two purposes:
1. **Proxy** — Forwards `/index` and `/search` requests to `face_search_service`
2. **Enrichment** — After search returns a `person_id`, the gateway queries the database to return all photos associated with that person

## API Endpoints

### `POST /index`

Trigger indexing of a Google Drive folder.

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

Search for a person across indexed photos.

**Request (multipart/form-data):**
| Field | Type | Description |
|-------|------|-------------|
| `image` | File | Face photo to search for |
| `drive_url` | String | Drive folder link to scope the search |

**Response:**
```json
{
  "person_id": "person_5",
  "count": 12,
  "photos": [
    {
      "photo_id": "1xYz...",
      "thumbnail_url": "https://lh3.googleusercontent.com/d/1xYz...=s400",
      "folder_id": "1abc..."
    }
  ]
}
```

## Project Structure

```
api_gateway/
├── app.py              # FastAPI application & route handlers
├── config.py           # Environment configuration (DB URL, service URLs, port)
├── database.py         # SQLAlchemy models (Person, Photo, Face, IndexedFolder)
├── requirements.txt    # Python dependencies
└── README.md           # This file
```

## File Details

| File | Purpose |
|------|---------|
| `app.py` | FastAPI app with CORS middleware, `/index` proxy, `/search` with DB enrichment |
| `config.py` | Loads `DATABASE_URL`, `INDEX_SERVICE_URL`, `PORT` from environment (with `.env` support via `python-dotenv`) |
| `database.py` | SQLAlchemy ORM models — `Person`, `Photo`, `Face`, `IndexedFolder` with relationships |

## Setup

```bash
cd api_gateway
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
```

### Environment Variables

Create a `.env` file in the **project root** (or set system env vars):

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | — | PostgreSQL connection string |
| `INDEX_SERVICE_URL` | `http://localhost:5000` | URL of face_search_service |
| `PORT` | `5001` | Port to run this gateway on |

### Run

```bash
python app.py
```

Server starts at `http://localhost:5001`

## Dependencies

- **fastapi** + **uvicorn** — ASGI web framework & server
- **requests** — HTTP client for proxying to face_search_service
- **python-multipart** — File upload handling
- **sqlalchemy** + **psycopg2-binary** — ORM & PostgreSQL driver
- **python-dotenv** — Load `.env` files
