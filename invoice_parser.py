"""
Invoice Parser - Extracts text from PDF and image invoices using OCR/parsing.
"""

from pathlib import Path
import pdfplumber
import pytesseract
from PIL import Image


def extract_text_from_pdf(filepath: str) -> str:
    """Extract text from a PDF file. Uses pdfplumber for text-based PDFs,
    falls back to OCR for scanned/image-based PDFs."""
    text_parts = []

    with pdfplumber.open(filepath) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text and page_text.strip():
                text_parts.append(page_text)
            else:
                # Scanned PDF — convert page to image and OCR
                img = page.to_image(resolution=300).original
                ocr_text = pytesseract.image_to_string(img)
                if ocr_text.strip():
                    text_parts.append(ocr_text)

    return "\n\n".join(text_parts)


def extract_text_from_image(filepath: str) -> str:
    """Extract text from an image file using Tesseract OCR."""
    img = Image.open(filepath)
    return pytesseract.image_to_string(img)


def extract_text(filepath: str) -> str:
    """Extract text from any supported file type."""
    path = Path(filepath)
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        return extract_text_from_pdf(filepath)
    elif suffix in (".png", ".jpg", ".jpeg", ".tiff", ".tif"):
        return extract_text_from_image(filepath)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python invoice_parser.py <file_path>")
        sys.exit(1)

    text = extract_text(sys.argv[1])
    print("--- Extracted Text ---")
    print(text)
