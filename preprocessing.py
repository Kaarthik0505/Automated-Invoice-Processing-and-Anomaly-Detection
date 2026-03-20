import cv2
import numpy as np
import gc

def preprocess_image(image_path, save_debug=False):

    image = cv2.imread(image_path)
    
    # -----------------------------
    # 1. RESIZE (UPSCALING FOR OCR)
    # -----------------------------
    # OCR engines perform much better on high-res images (300 DPI equivalent).
    # We will target a width of 1800px to ensure numbers are large enough to read.
    height, width = image.shape[:2]
    target_width = 1800
    
    scale = target_width / width
    new_width = int(width * scale)
    new_height = int(height * scale)
    
    # INTER_CUBIC is perfect for upscaling text
    image = cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_CUBIC)

    # Grayscale
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # -----------------------------
    # 2. DESKEW IMAGE (Kept your exact logic)
    # -----------------------------
    inverted = cv2.bitwise_not(gray)
    coords = np.column_stack(np.where(inverted > 0))
    angle = cv2.minAreaRect(coords)[-1]

    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle

    # Prevent rotating straight images due to table borders
    if abs(angle) < 1.0 or abs(90.0 - abs(angle)) < 1.0:
        angle = 0.0

    (h, w) = image.shape[:2]
    M = cv2.getRotationMatrix2D((w//2, h//2), angle, 1.0)

    deskewed = cv2.warpAffine(
        image,
        M,
        (w, h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE
    )

    # Convert again after rotation
    gray = cv2.cvtColor(deskewed, cv2.COLOR_BGR2GRAY)

    # -----------------------------
    # 3. BINARIZATION (Swapped to Otsu)
    # -----------------------------
    # Slight blur to remove digital artifacts/noise before thresholding
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)

    # Otsu's thresholding automatically calculates the optimal threshold value.
    # It is vastly superior for clean, digital text.
    _, thresh = cv2.threshold(
        blurred, 
        0, 
        255, 
        cv2.THRESH_BINARY + cv2.THRESH_OTSU
    )

    if save_debug:
        # Saving this helps you visually confirm the text is crisp and black
        cv2.imwrite("debug_preprocessed.jpg", thresh)

    # Clean up intermediate images to free memory
    gc.collect()
    
    return thresh