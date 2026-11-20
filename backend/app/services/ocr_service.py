import os
from typing import List, Dict, Any, Optional
import fitz # PyMuPDF
from PIL import Image
import io
from app.utils.logger import logger
from app.core.config import settings

# Optional pytesseract
try:
    import pytesseract
    if settings.TESSERACT_CMD and os.path.exists(settings.TESSERACT_CMD):
        pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD
    TESSERACT_AVAILABLE = True
except Exception as e:
    logger.warning(f"pytesseract not available or not configured: {e}")
    TESSERACT_AVAILABLE = False

class OCRService:
    @staticmethod
    def extract_text_from_pdf(pdf_path: str) -> List[Dict[str, Any]]:
        """
        Extracts text from each page of a PDF using PyMuPDF.
        If a page has fewer than 20 characters (scanned image), falls back to OCR.
        Returns a list of dicts: [{"page": 1, "text": "...", "ocr_applied": False}, ...]
        """
        results = []
        if not os.path.exists(pdf_path):
            logger.error(f"File not found: {pdf_path}")
            return results

        doc = None
        try:
            doc = fitz.open(pdf_path)
            for page_num in range(len(doc)):
                page = doc[page_num]
                text = page.get_text("text").strip()
                ocr_applied = False

                # If text is too sparse, this may be a scanned page -> run OCR
                if len(text) < 30 and TESSERACT_AVAILABLE:
                    try:
                        logger.info(f"Page {page_num + 1} of {pdf_path} appears scanned. Invoking OCR fallback...")
                        pix = page.get_pixmap(dpi=200)
                        img = Image.open(io.BytesIO(pix.tobytes("png")))
                        ocr_text = pytesseract.image_to_string(img)
                        if len(ocr_text.strip()) > len(text):
                            text = ocr_text.strip()
                            ocr_applied = True
                    except Exception as ocr_err:
                        logger.warning(f"OCR fallback failed on page {page_num + 1}: {ocr_err}")

                results.append({
                    "page": page_num + 1,
                    "text": text,
                    "ocr_applied": ocr_applied
                })
        except Exception as e:
            logger.error(f"Error extracting text from PDF {pdf_path}: {e}")
        finally:
            if doc:
                doc.close()

        return results

    @staticmethod
    def extract_text_from_image(image_path: str) -> List[Dict[str, Any]]:
        """Extracts text from an image file using OCR."""
        text = ""
        ocr_applied = False
        if TESSERACT_AVAILABLE and os.path.exists(image_path):
            try:
                img = Image.open(image_path)
                text = pytesseract.image_to_string(img).strip()
                ocr_applied = True
            except Exception as e:
                logger.error(f"OCR error on image {image_path}: {e}")
        return [{
            "page": 1,
            "text": text,
            "ocr_applied": ocr_applied
        }]
