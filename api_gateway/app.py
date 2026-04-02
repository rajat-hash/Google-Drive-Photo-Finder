from fastapi import FastAPI, UploadFile, File, HTTPException, Depends, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import requests
from config import DATABASE_URL, INDEX_SERVICE_URL, PORT
from database import init_db, get_session, Person, Photo, Face
import uvicorn

app = FastAPI(title="Face Search Gateway")

# ... (init and index route same)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

engine = init_db()

# --- Pydantic Models for Proxy Request ---
class IndexRequest(BaseModel):
    drive_url: str
    force_reindex: bool = False

# --- Routes ---

@app.post("/index")
async def index_proxy(data: IndexRequest):
    """
    Forward index request to Face Search Service.
    """
    try:
        # Forward to microservice
        payload = data.model_dump()
        resp = requests.post(f"{INDEX_SERVICE_URL}/index", json=payload)
        
        if resp.status_code != 200:
             try:
                 detail = resp.json()
             except:
                 detail = resp.text
             raise HTTPException(status_code=resp.status_code, detail=detail)
             
        return resp.json()

    except requests.exceptions.RequestException as e:
        raise HTTPException(status_code=503, detail=f"Indexing Service Unreachable: {e}")

@app.post("/search")
async def search_proxy(image: UploadFile = File(...), drive_url: str = Form(...)):
    """
    1. Upload image to Face Search Service to get Person ID.
       (Requires drive_url to scope search)
    2. Query Database for all photos of that person.
    3. Return photo details.
    """
    try:
        # 1. Get Person ID from Service
        file_content = await image.read()
        files = {'image': (image.filename, file_content, image.content_type)}
        data = {'drive_url': drive_url}
        
        resp = requests.post(f"{INDEX_SERVICE_URL}/search", files=files, data=data)
        
        if resp.status_code != 200:
            try:
                 detail = resp.json()
            except:
                 detail = resp.text
            raise HTTPException(status_code=resp.status_code, detail=detail)
            
        data = resp.json()
        person_id = data.get("person_id")
        
        if not person_id:
            return {"message": "No matching person found", "photos": []}
            
        # 2. Query Database
        session = get_session(engine)
        try:
            # Join Face -> Photo to get details
            results = session.query(Photo).join(Face).filter(Face.person_id == person_id).all()
            
            photos = []
            seen_ids = set()
            for p in results:
                if p.id not in seen_ids:
                    print(f"DEBUG: Found photo {p.id}, thumb: {p.thumbnail_url}")
                    photos.append({
                        "photo_id": p.id,
                        "thumbnail_url": p.thumbnail_url,
                        "folder_id": p.folder_id
                    })
                    seen_ids.add(p.id)
            
            print(f"DEBUG: Returning {len(photos)} photos for person {person_id}")
            
            return {
                "person_id": person_id,
                "count": len(photos),
                "photos": photos
            }
            
        finally:
            session.close()

    except requests.exceptions.RequestException as e:
        raise HTTPException(status_code=503, detail=f"Indexing Service Unreachable: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=PORT)
