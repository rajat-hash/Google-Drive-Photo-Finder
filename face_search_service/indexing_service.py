from drive_utils import extract_folder_id, list_drive_files
from image_loader import batch_download_images
from index_manager import IndexManager
from storage import StorageManager
from database import init_db, get_session, Photo, Face, IndexedFolder
from datetime import datetime
from PIL import Image, ImageOps
import pillow_heif
import io
import cv2
import numpy as np
import hashlib

# Register HEIC opener
pillow_heif.register_heif_opener()

class IndexingService:
    def __init__(self, face_pipeline):
        self.face_pipeline = face_pipeline
        self.engine = init_db()

    def index_folder(self, drive_url, force_reindex=False):
        # 1. Extract Folder ID
        folder_id = extract_folder_id(drive_url)
        if not folder_id:
            raise ValueError("Invalid Drive URL")
            
        print(f"Processing Folder ID: {folder_id}")
        
        # 2. Setup Persistence
        folder_hash = hashlib.md5(folder_id.encode()).hexdigest() 
        storage = StorageManager()
        
        # Create DB Session
        session = get_session(self.engine)
        
        try:
            # Check if already indexed
            existing_record = session.query(IndexedFolder).get(folder_hash)
            if existing_record and not force_reindex:
                print(f"Folder {folder_id} already indexed at {existing_record.created_at}")
                return {
                    "message": f"Folder already indexed (at {existing_record.created_at}). Use Force Re-index to update.",
                    "folder_id": folder_id,
                    "stats": {"processed": 0, "indexed": 0}
                }
        
            # Load existing FAISS index (Specific to this folder)
            index = storage.load_index(folder_hash)
            
            index_mgr = IndexManager(session, faiss_index=index)
            
            # 3. List Files from Drive
            try:
                drive_files = list_drive_files(folder_id)
            except Exception as e:
                raise Exception(f"Failed to list Drive files: {str(e)}")
                
            if not drive_files:
                return {
                    "message": "No images found in Drive folder", 
                    "folder_id": folder_id,
                    "stats": {"processed": 0, "indexed": 0}
                }

            # Filter out already indexed files using DB
            drive_file_ids = [f['photo_id'] for f in drive_files]
            
            existing_photos = session.query(Photo.id).filter(Photo.id.in_(drive_file_ids)).all()
            existing_photo_ids = set([p[0] for p in existing_photos])
            
            files_to_process = []
            for f in drive_files:
                if f['photo_id'] not in existing_photo_ids:
                    files_to_process.append(f)
            
            print(f"Found {len(drive_files)} images, {len(existing_photo_ids)} already indexed. processing {len(files_to_process)} new.")
            
            if not files_to_process:
                 # Even if no new files, ensure we mark as indexed if missing? 
                 # Or update timestamp?
                 if not existing_record:
                     new_record = IndexedFolder(id=folder_hash, folder_id=folder_id, drive_url=drive_url)
                     session.add(new_record)
                     session.commit()
                     
                 return {
                    "message": "All images already indexed", 
                    "folder_id": folder_id,
                    "stats": {
                        "total_images": len(drive_files),
                        "newly_processed": 0,
                        "total_faces": index_mgr.index.ntotal if index_mgr.index else 0
                    }
                }

            # 4. Download Thumbnails (Parallel)
            downloaded_images = batch_download_images(files_to_process)
            
            # 5. Pipeline Analysis
            new_faces_count = 0
            processed_count = 0
            
            for file_obj, img_arr, orientation in downloaded_images:
                if img_arr is None:
                    continue
                    
                photo_id = file_obj['photo_id']
                photo_url = file_obj.get('thumbnail_url')
                
                # Detect Faces
                faces = self.face_pipeline.process_image(img_arr)
                
                # Index Faces
                for face in faces:
                    is_high_yaw = face.get('is_high_yaw', False)
                    # Convert numpy bbox to list for JSON serialization
                    bbox = face['bbox'].tolist() if hasattr(face['bbox'], 'tolist') else face['bbox']
                    
                    person_id, is_new = index_mgr.add_face(
                        face['embedding'], 
                        photo_id, 
                        folder_id, # Pass folder_id for scoping AND collision check
                        photo_url, 
                        is_high_yaw=is_high_yaw,
                        bbox=bbox
                    )
                    new_faces_count += 1
                
                processed_count += 1
                
            # 6. Save Updated Index (Specific to folder)
            if new_faces_count > 0:
                storage.save_index(index_mgr.index, folder_hash)
                print("Index saved successfully.")
            
            # 7. Update IndexedFolder Record
            if existing_record:
                existing_record.created_at = datetime.utcnow()
                existing_record.drive_url = drive_url
            else:
                new_record = IndexedFolder(id=folder_hash, folder_id=folder_id, drive_url=drive_url)
                session.add(new_record)
                
            session.commit()
                
            return {
                "message": "Indexing complete",
                "folder_id": folder_id,
                "stats": {
                    "total_images_in_drive": len(drive_files),
                    "newly_processed": processed_count,
                    "new_faces_found": new_faces_count,
                    "total_indexed_faces": index_mgr.index.ntotal
                }
            }
        finally:
            session.close()

    def identify_person(self, image_bytes, drive_url):
        """
        Identify person from image bytes.
        Scoped to the provided drive_url (folder).
        """
        # Extract folder ID
        folder_id = extract_folder_id(drive_url)
        if not folder_id:
             return {"person_id": None, "message": "Invalid Drive URL"}
        
        folder_hash = hashlib.md5(folder_id.encode()).hexdigest()
        
        # Decode image
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if img is None:
             print("DEBUG: cv2.imdecode failed, trying PIL (for HEIC/other formats)...")
             try:
                 pil_img = Image.open(io.BytesIO(image_bytes))
                 pil_img = ImageOps.exif_transpose(pil_img)
                 if pil_img.mode != 'RGB':
                     pil_img = pil_img.convert('RGB')
                 img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
             except Exception as e:
                 print(f"DEBUG: PIL decoding failed: {e}")
        
        if img is None:
             raise ValueError("Could not decode image")
             
        # Detect Faces
        faces = self.face_pipeline.process_image(img)
        if not faces:
            return {"person_id": None, "message": "No faces detected"}
            
        # Take the largest face or first
        target_face = faces[0]
        embedding = target_face['embedding']
        is_high_yaw = target_face.get('is_high_yaw', False)
        
        # Load Specific Index
        storage = StorageManager()
        flow_index = storage.load_index(folder_hash)
        
        if not flow_index or flow_index.ntotal == 0:
             return {"person_id": None, "message": "Index not found or empty for this folder"}
        
        # Search
        session = get_session(self.engine)
        try:
            index_mgr = IndexManager(session, faiss_index=flow_index)
            # Search scoped to folder
            person_id = index_mgr.search_face(embedding, folder_id, is_high_yaw=is_high_yaw)
            
            if person_id:
                return {"person_id": person_id}
            else:
                return {"person_id": None, "message": "Unknown person in this folder"}
        finally:
            session.close()
