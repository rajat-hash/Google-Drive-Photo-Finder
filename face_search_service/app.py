from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from pydantic import BaseModel
from face_pipeline import FacePipeline
from indexing_service import IndexingService
import uvicorn

app = FastAPI(title="Face Search Service")

# ... (rest of init)

# --- Initialization ---
print("Initializing Global Face Pipeline...")
FACE_PIPELINE = FacePipeline()

# Ensure we have the service ready
print("Global Face Pipeline and Service Ready.")
INDEXING_SERVICE = IndexingService(FACE_PIPELINE)

# --- Pydantic Models ---
class IndexRequest(BaseModel):
    drive_url: str
    force_reindex: bool = False

# --- Routes ---

@app.post("/index")
async def index_folder_endpoint(request: IndexRequest):
    """
    Trigger indexing of a Google Drive folder.
    """
    try:
        # Pydantic handles validation
        drive_url = request.drive_url
        force_reindex = request.force_reindex
        
        # Call Logic
        result = INDEXING_SERVICE.index_folder(drive_url, force_reindex=force_reindex)
            
        return result

    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        print(f"Error in /index: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/search")
async def search_face_endpoint(image: UploadFile = File(...), drive_url: str = Form(...)):
    """
    Identifies the person in the uploaded image.
    Scoped to the specific Drive Folder.
    Returns: { "person_id": "..." }
    """
    try:
        # Read file bytes
        image_bytes = await image.read()
        
        if not image_bytes:
             raise HTTPException(status_code=400, detail="Empty image file")
        
        result = INDEXING_SERVICE.identify_person(image_bytes, drive_url)
        return result

    except Exception as e:
        print(f"Error in /search: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)
