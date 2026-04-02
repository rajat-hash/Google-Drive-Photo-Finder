import numpy as np
import faiss
from database import Person, Photo, Face
from config import (
    FACE_SIM_THRESHOLD_HIGH, 
    FACE_SIM_THRESHOLD_LOW, 
    FACE_SIM_THRESHOLD_SIDE_PROFILE,
    EMBEDDING_DIM
)

class IndexManager:
    def __init__(self, session, faiss_index=None):
        self.session = session
        
        # Initialize FAISS
        if faiss_index:
            self.index = faiss_index
        else:
            self.index = faiss.IndexFlatIP(EMBEDDING_DIM)
            
        # Helper to generate IDs
        # Find next available ID
        # Note: String IDs "person_X" make sorting tricky directly in SQL if not careful.
        # We will scan reasonably or rely on counter.
        self.next_person_id_counter = 0
        # Simple heuristic: Count total persons and start checking from there
        count = self.session.query(Person).count()
        self.next_person_id_counter = count

    def add_face(self, embedding, photo_id, folder_id, photo_url=None, is_high_yaw=False, bbox=None):
        """
        Identity Assignment Algorithm (DB Backed):
        1. Normalize embedding
        2. Search FAISS (Top-K = 1)
        3. If similarity >= threshold -> reuse person_id from DB
        4. Else -> create new person_id in DB
        5. Insert Face record
        """
        # Ensure embedding is 2D array (1, 512)
        embedding_reshaped = embedding.reshape(1, -1).astype('float32')
        faiss.normalize_L2(embedding_reshaped)
        
        assigned_person_id = None
        
        if self.index.ntotal > 0:
            # Search top 1 (Max Similarity)
            D, I = self.index.search(embedding_reshaped, 1)
            best_sim = D[0][0]
            best_idx = int(I[0][0])
            
            # Application of Rules:
            
            # Determine threshold based on Pose
            current_threshold = FACE_SIM_THRESHOLD_HIGH
            if is_high_yaw:
                current_threshold = FACE_SIM_THRESHOLD_SIDE_PROFILE
            
            # 1. Main Match
            if best_sim >= current_threshold:
                # Retrieve Person ID from DB based on FAISS index position
                # SCOPED: Must match folder_id to avoid collision across indexes
                existing_face = self.session.query(Face).join(Photo).filter(
                    Face.index_pos == best_idx,
                    Photo.folder_id == folder_id
                ).first()
                
                if existing_face:
                     assigned_person_id = existing_face.person_id
                     if is_high_yaw:
                         print(f"[Side Profile Match] Sim: {best_sim:.3f} >= {current_threshold} -> {assigned_person_id}")
                else:
                    print(f"WARNING: FAISS index {best_idx} found but no DB record in folder {folder_id}!")
            
            # 2. Weak Match
            elif not is_high_yaw and best_sim >= FACE_SIM_THRESHOLD_LOW:
                 existing_face = self.session.query(Face).join(Photo).filter(
                    Face.index_pos == best_idx,
                    Photo.folder_id == folder_id
                 ).first()
                 if existing_face:
                    assigned_person_id = existing_face.person_id
                    print(f"[Weak Match] Sim: {best_sim:.3f} -> {assigned_person_id}")
                
        is_new_entry = False
        
        # Create Entity if needed
        # 1. Ensure Photo exists
        photo = self.session.query(Photo).get(photo_id)
        if not photo:
            photo = Photo(id=photo_id, thumbnail_url=photo_url, folder_id=folder_id)
            self.session.add(photo)
        elif photo.folder_id != folder_id:
            # Update folder_id if it was missing/different? (Unlikely for same photo ID)
            pass 
        
        # 2. Ensure Person exists (or create new)
        if assigned_person_id is None:
            while True:
                candidate_id = f"person_{self.next_person_id_counter}"
                if not self.session.query(Person).get(candidate_id):
                    assigned_person_id = candidate_id
                    break
                self.next_person_id_counter += 1
            
            is_new_entry = True
            
            new_person = Person(id=assigned_person_id)
            self.session.add(new_person)
            self.next_person_id_counter += 1
            
        # 3. Add to FAISS and DB
        self.index.add(embedding_reshaped)
        new_pos = self.index.ntotal - 1
        
        new_face = Face(
            person_id=assigned_person_id,
            photo_id=photo_id,
            index_pos=new_pos,
            embedding=None, 
            bbox=bbox, 
            is_high_yaw=is_high_yaw
        )
        self.session.add(new_face)
        
        self.session.commit()
        
        return assigned_person_id, is_new_entry

    def search_face(self, embedding, folder_id, is_high_yaw=False):
        """
        Search for a matching person in the index.
        Returns: person_id or None
        """
        if self.index.ntotal == 0:
            return None
            
        embedding_reshaped = embedding.reshape(1, -1).astype('float32')
        faiss.normalize_L2(embedding_reshaped)
        
        # Search Top 1
        D, I = self.index.search(embedding_reshaped, 1)
        best_sim = D[0][0]
        best_idx = int(I[0][0])
        
        # Determine threshold
        threshold = FACE_SIM_THRESHOLD_HIGH
        if is_high_yaw:
            threshold = FACE_SIM_THRESHOLD_SIDE_PROFILE
            
        if best_sim >= threshold:
             existing_face = self.session.query(Face).join(Photo).filter(
                 Face.index_pos == best_idx,
                 Photo.folder_id == folder_id
             ).first()
             
             if existing_face:
                 return existing_face.person_id
        
        return None
