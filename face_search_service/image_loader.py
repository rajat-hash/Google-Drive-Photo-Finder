import requests
import numpy as np
import cv2
import re
from PIL import Image
import pillow_heif
import io

# Register HEIC opener
pillow_heif.register_heif_opener()
from concurrent.futures import ThreadPoolExecutor, as_completed
from config import MAX_DOWNLOAD_THREADS

def auto_rotate_image(image):
    """
    Rotates generic PIL Image based on EXIF orientation.
    Returns: (rotated_image, orientation_value)
    """
    orientation_val = 0
    try:
        exif = image._getexif()
        if exif:
            orientation_val = exif.get(274, 0)  # Orientation tag
            if orientation_val == 3:
                image = image.rotate(180, expand=True)
            elif orientation_val == 6:
                image = image.rotate(270, expand=True)
            elif orientation_val == 8:
                image = image.rotate(90, expand=True)
    except Exception:
        pass
    return image, orientation_val

def download_thumbnail(file_obj):
    """
    Downloads thumbnail for a single file object.
    Returns (photo_id, image_array, orientation) or (id, None, 0) on failure.
    """
    url = file_obj['thumbnail_url']
    pid = file_obj['photo_id']
    
    try:
        # Request high res thumbnail if possible
        if "=s" in url:
            url = re.sub(r'=s\d+', '=s1000', url)
            
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        
        # Load with PIL to handle EXIF rotation
        image = Image.open(io.BytesIO(resp.content))
        image, orientation = auto_rotate_image(image)
        
        # Convert to OpenCV format (BGR)
        img_array = np.array(image)
        
        # Handle different modes
        if img_array.ndim == 2:
            # Grayscale to BGR
            img = cv2.cvtColor(img_array, cv2.COLOR_GRAY2BGR)
        elif img_array.shape[2] == 4:
            # RGBA to BGR
            img = cv2.cvtColor(img_array, cv2.COLOR_RGBA2BGR)
        else:
            # RGB to BGR
            # PIL is RGB, OpenCV is BGR
            img = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
            
        return file_obj, img, orientation
        
    except Exception as e:
        # print(f"Failed to download {pid}: {e}") # Verbose error suppressed
        return file_obj, None, 0

def batch_download_images(files_list):
    """
    Downloads images in parallel.
    Generator that yields (file_obj, image, orientation) as they finish.
    """
    print(f"[Loader] Starting download for {len(files_list)} files with {MAX_DOWNLOAD_THREADS} threads...")
    
    with ThreadPoolExecutor(max_workers=MAX_DOWNLOAD_THREADS) as executor:
        # Create a map of future -> file_obj
        future_to_file = {
            executor.submit(download_thumbnail, f): f 
            for f in files_list
        }
        
        for future in as_completed(future_to_file):
            file_obj, img, orientation = future.result()
            if img is not None:
                yield file_obj, img, orientation
