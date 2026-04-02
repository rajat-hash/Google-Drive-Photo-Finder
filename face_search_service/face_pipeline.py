import numpy as np
import cv2
import warnings
from PIL import Image, ImageOps
import pillow_heif

# Register HEIC opener
pillow_heif.register_heif_opener()

# Suppress warnings from insightface internals
warnings.filterwarnings("ignore", category=FutureWarning, module="insightface")
warnings.filterwarnings("ignore", category=UserWarning, module="insightface")

from insightface.app import FaceAnalysis
from config import DETECTION_SIZE, MIN_FACE_SIZE, MAX_YAW_THRESHOLD, MIN_ROLL_THRESHOLD

class FacePipeline:
    def __init__(self):
        print("[FacePipeline] Initializing InsightFace (buffalo_l)...")
        # Initialize the app with the buffalo_l model pack (detection + recognition)
        self.app = FaceAnalysis(name='buffalo_l', providers=['CPUExecutionProvider'])
        
        # Prepare the model with a fixed detection size (square is usually better for detectors)
        # ctx_id=0 for GPU, -1 for CPU (but providers list controls it mainly)
        # We use CPU by default as requested.
        self.app.prepare(ctx_id=0, det_size=DETECTION_SIZE)
        print("[FacePipeline] Model loaded successfully.")

    def _rotate_point(self, point, rotation_code, w, h):
        """Maps a point (x,y) from Original -> Rotated image coords."""
        x, y = point
        if rotation_code == cv2.ROTATE_90_COUNTERCLOCKWISE:
            return (y, w - 1 - x)
        elif rotation_code == cv2.ROTATE_90_CLOCKWISE:
            return (h - 1 - y, x)
        elif rotation_code == cv2.ROTATE_180:
            return (w - 1 - x, h - 1 - y)
        return (x, y)

    def process_image(self, img):
        if img is None:
            return []

        # 1. Initial Detection
        faces = self.app.get(img)
        results = []
        
        orig_h, orig_w = img.shape[:2]

        for face in faces:
            # Check face size first
            bbox = face.bbox.astype(int)
            w = bbox[2] - bbox[0]
            h = bbox[3] - bbox[1]
            if w < MIN_FACE_SIZE or h < MIN_FACE_SIZE:
                continue
                
            # Check Pose (Pitch, Yaw, Roll) if available
            # InsightFace Pose: [Pitch, Yaw, Roll]
            pitch, yaw, roll = 0, 0, 0
            if face.pose is not None:
                pitch, yaw, roll = face.pose
                
            # 2. Check Yaw (Side Profile Filtering)
            # If high yaw, we accept the face AS IS (no rotation correction) because 
            # rotating a side profile based on eye angle is often unreliable/unnecessary.
            is_high_yaw = abs(yaw) > MAX_YAW_THRESHOLD

            # 3. Check Rotation (Roll) - Only if NOT high yaw
            rotation_code = None
            rotated_crop_img = None
            rotated_full_img = None
            
            # Determine needed rotation to make face upright
            # If roll is small, leave as-is (MIN_ROLL_THRESHOLD)
            if not is_high_yaw and abs(roll) > MIN_ROLL_THRESHOLD:
                if 45 < roll < 135:
                    # Face is +90 (CW). Needs CCW.
                    rotation_code = cv2.ROTATE_90_COUNTERCLOCKWISE
                elif -135 < roll < -45:
                    # Face is -90 (CCW). Needs CW.
                    rotation_code = cv2.ROTATE_90_CLOCKWISE
                elif abs(roll) > 135:
                    rotation_code = cv2.ROTATE_180
            
            final_embedding = face.normed_embedding
            
            # 4. Re-process if significant rotation detected
            if rotation_code is not None:
                # print(f"DEBUG: Face {bbox} has roll {roll:.1f}. Rotating code: {rotation_code}")
                
                # Rotate entire image
                img_rot = cv2.rotate(img, rotation_code)
                faces_rot = self.app.get(img_rot)
                
                # Check if we found faces in rotated image
                if faces_rot:
                    # Map original center -> rotated center
                    cx = (bbox[0] + bbox[2]) / 2
                    cy = (bbox[1] + bbox[3]) / 2
                    rot_cx, rot_cy = self._rotate_point((cx, cy), rotation_code, orig_w, orig_h)
                    
                    best_match = None
                    min_dist = float('inf')
                    
                    for f_rot in faces_rot:
                        # Center of candidate
                        rc_box = f_rot.bbox
                        rc_cx = (rc_box[0] + rc_box[2]) / 2
                        rc_cy = (rc_box[1] + rc_box[3]) / 2
                        
                        dist = (rc_cx - rot_cx)**2 + (rc_cy - rot_cy)**2
                        if dist < min_dist:
                            min_dist = dist
                            best_match = f_rot
                    
                    # Threshold for matching
                    threshold_dist = (max(orig_w, orig_h)/10)**2
                    if best_match and min_dist < threshold_dist:
                        final_embedding = best_match.normed_embedding
                        print(f"DEBUG: [Fixed Rotation] Roll {roll:.1f}° -> Re-detected face with score {best_match.det_score:.2f}")
                        
                        # Store images for debugging/saving
                        # Crop the fixed face from the ROTATED image
                        rot_bbox = best_match.bbox.astype(int)
                        # Clip to bounds
                        rh, rw = img_rot.shape[:2]
                        rx1, ry1 = max(0, rot_bbox[0]), max(0, rot_bbox[1])
                        rx2, ry2 = min(rw, rot_bbox[2]), min(rh, rot_bbox[3])
                        
                        rotated_crop_img = None
                        if rx2 > rx1 and ry2 > ry1:
                            rotated_crop_img = img_rot[ry1:ry2, rx1:rx2].copy()
                            
                        # Save rotated full image too (copy to allow safe saving)
                        rotated_full_img = img_rot.copy()
                        
                    else:
                        print(f"DEBUG: [Rotation Failed] Roll {roll:.1f}° -> rotated face not matched (Dist: {min_dist:.1f}, Thresh: {threshold_dist:.1f})")

            if final_embedding is None:
                continue

            face_data = {
                "embedding": final_embedding,
                "bbox": bbox, # Keep ORIGINAL coordinates
                "score": face.det_score,
                "is_high_yaw": is_high_yaw
            }
            
            # Attach rotated data if available
            if rotated_crop_img is not None:
                face_data["rotated_crop"] = rotated_crop_img
            if rotated_full_img is not None:
                face_data["rotated_full"] = rotated_full_img
                
            results.append(face_data)
            
        return results

    def get_embedding_from_file(self, file_path):
        """
        Helper for the search image path.
        """
        img = None
        # Try loading with PIL (supports HEIC via pillow_heif + EXIF rotation)
        try:
            pil_img = Image.open(file_path)
            pil_img = ImageOps.exif_transpose(pil_img)
            
            if pil_img.mode != 'RGB':
                pil_img = pil_img.convert('RGB')
                
            img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
        except Exception as e:
            print(f"Failed to load image with PIL: {e}")
            # Fallback to standard CV2
            img = cv2.imread(file_path)
                
        if img is None:
            raise ValueError(f"Could not read image at {file_path}")
        
        results = self.process_image(img)
        if not results:
            return None
            
        # Return the largest face found (assuming user uploads a clear photo of 1 person)
        # Sort by bbox area
        results.sort(key=lambda x: (x['bbox'][2]-x['bbox'][0]) * (x['bbox'][3]-x['bbox'][1]), reverse=True)
        return results[0]['embedding']
