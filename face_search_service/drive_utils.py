import re
import sys
from googleapiclient.discovery import build
from config import GOOGLE_API_KEY

def extract_folder_id(url):
    """
    Extracts folder ID from a Google Drive URL.
    Supports formats like:
    - https://drive.google.com/drive/folders/1sAg...
    - 1sAg... (direct ID)
    """
    # Regex for ID (approx 33 chars, alphanumeric + _ -)
    id_pattern = r'([a-zA-Z0-9_-]{33,})'
    
    match = re.search(id_pattern, url)
    if match:
        return match.group(1)
    
    raise ValueError(f"Could not extract valid Folder ID from: {url}")

def list_drive_files(folder_id):
    """
    Lists all image files in a public Google Drive folder locally.
    Uses API Key (Public access only).
    """
    if "YOUR_API_KEY" in GOOGLE_API_KEY:
        print("ERROR: GOOGLE_API_KEY is not set in config.py or environment.")
        sys.exit(1)

    try:
        service = build('drive', 'v3', developerKey=GOOGLE_API_KEY)
        
        all_images = []
        # Queue for folders to process (bfs)
        folder_queue = [folder_id]
        processed_folders = set()
        
        print(f"[Drive] Starting recursive scan from: {folder_id}...")
        
        while folder_queue:
            current_folder_id = folder_queue.pop(0)
            
            if current_folder_id in processed_folders:
                continue
            processed_folders.add(current_folder_id)
            
            # print(f"[Drive] Scanning folder: {current_folder_id}")
            
            page_token = None
            while True:
                # Query: Inside folder ID, AND (mimeType is image OR folder), AND not trashed
                query = f"'{current_folder_id}' in parents and (mimeType contains 'image/' or mimeType = 'application/vnd.google-apps.folder') and trashed = false"
                
                try:
                    response = service.files().list(
                        q=query,
                        fields="nextPageToken, files(id, name, mimeType, thumbnailLink)",
                        pageSize=1000,
                        pageToken=page_token
                    ).execute()
                    
                    files = response.get('files', [])
                    
                    for f in files:
                        if f['mimeType'] == 'application/vnd.google-apps.folder':
                            # Add sub-folder to queue
                            folder_queue.append(f['id'])
                        elif 'image/' in f['mimeType']:
                            # It's an image
                            if f.get('thumbnailLink'):
                                all_images.append({
                                    "id": f["id"], # Keep original key names consistent with API response structure logic below
                                    "name": f["name"],
                                    "thumbnailLink": f["thumbnailLink"]
                                })
                    
                    page_token = response.get('nextPageToken', None)
                    if not page_token:
                        break
                except Exception as e:
                     print(f"[Drive] Error scanning specific folder {current_folder_id}: {e}")
                     break
        
        # Format output
        valid_files = [
            {
                "photo_id": f["id"],
                "name": f["name"],
                "thumbnail_url": f"https://lh3.googleusercontent.com/d/{f['id']}=s400"
            }
            for f in all_images
        ]
        
        print(f"[Drive] Recursive scan complete. Found {len(valid_files)} images in {len(processed_folders)} folders.")
        return valid_files

    except Exception as e:
        print(f"[Drive] Error listing files: {e}")
        return []
