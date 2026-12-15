
import os
import shutil
import pytesseract

from PIL import Image, ImageOps


# TESSERACT CONFIGURATION

tesseract_path = shutil.which("tesseract")

if not tesseract_path:

    default_path = (
        r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    )

    if os.path.exists(default_path):
        tesseract_path = default_path

if tesseract_path:
    pytesseract.pytesseract.tesseract_cmd = tesseract_path


# SCREENSHOT ANALYSIS

def analyze_screenshot(file):

    if not tesseract_path:

        raise ValueError(
            "Tesseract OCR is not installed or configured."
        )

    try:

        image = Image.open(file)

        if image.width * image.height > 20000000:

            raise ValueError("Image dimensions are too large.")

        image = ImageOps.exif_transpose(image)
        image = image.convert("RGB")

        width, height = image.size

        processed = ImageOps.grayscale(image)

        processed = ImageOps.autocontrast(processed)

        text = pytesseract.image_to_string(
            processed,
            config="--psm 11",
            timeout=20
        ).strip()

        if not text:

            raise ValueError(
                "No readable text was detected in the screenshot."
            )

        return {
            "title": "Screenshot Analysis",
            "text": text,
            "elements": [],
            "method": "Tesseract OCR",
            "coverage": "Uploaded screenshot text only",
            "scan_status": "Content extracted",
            "characters_scanned": len(text),
            "elements_scanned": 0,
            "image_width": width,
            "image_height": height
        }

    except Exception as error:

        raise ValueError(
            "Screenshot analysis failed: " + str(error)
        )


# INDEPENDENT TEST

if __name__ == "__main__":

    path = input("Enter screenshot file path: ")

    path = path.strip().strip('"')

    try:

        result = analyze_screenshot(path)

        print("\nSCREENSHOT ANALYSIS SUCCESSFUL")

        print("Method:", result["method"])

        print("Characters extracted:",
              result["characters_scanned"])

        print("\nACTUAL EXTRACTED TEXT:\n")

        print(result["text"])

    except Exception as error:

        print(error)
