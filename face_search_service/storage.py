import os
import faiss
from config import CACHE_DIR

class StorageManager:
    def __init__(self):
        self.cache_dir = CACHE_DIR
        os.makedirs(self.cache_dir, exist_ok=True)

    def _get_index_path(self, folder_hash):
        return os.path.join(self.cache_dir, f"{folder_hash}.index")

    def save_index(self, index, folder_hash):
        """
        Save FAISS index to disk.
        """
        index_path = self._get_index_path(folder_hash)
        faiss.write_index(index, index_path)
        print(f"[Storage] Saved index for hash: {folder_hash}")

    def load_index(self, folder_hash):
        """
        Load FAISS index from disk.
        Returns index or None.
        """
        index_path = self._get_index_path(folder_hash)
        
        if not os.path.exists(index_path):
            return None
            
        try:
            index = faiss.read_index(index_path)
            print(f"[Storage] Loaded cached index for hash: {folder_hash}")
            return index
        except Exception as e:
            print(f"[Storage] structure corrupt or error loading: {e}")
            return None

    def exists(self, folder_hash):
        index_path = self._get_index_path(folder_hash)
        return os.path.exists(index_path)
