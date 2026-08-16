from PIL import Image
import io
import base64
from typing import Tuple, Optional

def resize_image(image_data: bytes, max_width: int = 1920, max_height: int = 1080) -> bytes:
    """Resize image while maintaining aspect ratio"""
    try:
        image = Image.open(io.BytesIO(image_data))
        
        # Calculate new dimensions
        width, height = image.size
        ratio = min(max_width / width, max_height / height)
        
        if ratio < 1:
            new_width = int(width * ratio)
            new_height = int(height * ratio)
            image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        # Save to bytes
        output = io.BytesIO()
        format = image.format or 'JPEG'
        image.save(output, format=format, quality=85, optimize=True)
        
        return output.getvalue()
    except Exception:
        return image_data

def get_image_dimensions(image_data: bytes) -> Optional[Tuple[int, int]]:
    """Get image dimensions"""
    try:
        image = Image.open(io.BytesIO(image_data))
        return image.size
    except Exception:
        return None

def convert_to_base64(image_data: bytes) -> str:
    """Convert image data to base64 string"""
    return base64.b64encode(image_data).decode('utf-8')

def extract_image_metadata(image_data: bytes) -> dict:
    """Extract basic image metadata"""
    try:
        image = Image.open(io.BytesIO(image_data))
        
        metadata = {
            'format': image.format,
            'mode': image.mode,
            'size': image.size,
            'has_transparency': image.mode in ('RGBA', 'LA') or 'transparency' in image.info
        }
        
        # Extract EXIF data if available
        if hasattr(image, '_getexif') and image._getexif():
            metadata['exif'] = dict(image._getexif())
        
        return metadata
    except Exception:
        return {}
