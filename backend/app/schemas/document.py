from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel

class ExtractedFieldResponse(BaseModel):
    id: int
    field_name: str
    field_value: Optional[str]
    confidence: float
    source_page: int
    validation_status: str

    class Config:
        from_attributes = True

class DocumentResponse(BaseModel):
    id: int
    claim_id: int
    document_type: str
    original_filename: str
    stored_filename: str
    file_size: int
    mime_type: str
    is_ocr_applied: bool
    uploaded_at: datetime
    extracted_fields: List[ExtractedFieldResponse] = []

    class Config:
        from_attributes = True
