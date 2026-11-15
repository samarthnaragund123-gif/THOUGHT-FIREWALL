from pydantic import BaseModel
from typing import List, Optional, Any

class AnalyzeRequest(BaseModel):
    text: str

class Highlight(BaseModel):
    text: str
    explanation: str
    type: str

class AnalyzeResponse(BaseModel):
    overallScore: float
    severity: str
    radarData: List[int]
    detectedTechniques: List[str]
    highlights: List[Highlight]
    aiDetection: dict
    misinformation: dict
    flags: Optional[List[Any]] = None
    aiSummary: Optional[str] = None
    reportId: Optional[str] = None

class DetectMessageRequest(BaseModel):
    message: str

class DetectMessageResponse(BaseModel):
    message: str
    is_spam: bool
    label: str
    label_id: int
    spam_score: float
    spam_probability: float
    confidence: float
    inference_time_ms: float
    model_name: str

