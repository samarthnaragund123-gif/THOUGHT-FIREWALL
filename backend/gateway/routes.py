import os
import json
import hashlib
from fastapi import APIRouter, HTTPException
from .schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    DetectMessageRequest,
    DetectMessageResponse
)
from .orchestrator import run_orchestration
from .spam_classifier_service import get_sms_classifier_service

router = APIRouter()

latest_analysis_cache = {}
CACHE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "cache"))
os.makedirs(CACHE_DIR, exist_ok=True)

@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_endpoint(request: AnalyzeRequest):
    """
    Main entry point for text analysis.
    Calls the orchestrator to coordinate all agents.
    """
    result = await run_orchestration(request.text)
    
    report_id = hashlib.md5(request.text.encode('utf-8')).hexdigest()
    result["reportId"] = report_id
    latest_analysis_cache[report_id] = result
    
    # Save to disk cache so server reloads do not lose the report
    try:
        cache_file = os.path.join(CACHE_DIR, f"{report_id}.json")
        with open(cache_file, "w", encoding="utf-8") as f:
            json.dump(result, f)
    except Exception:
        pass
    
    return result

@router.get("/analyze/{report_id}", response_model=AnalyzeResponse)
async def get_report_endpoint(report_id: str):
    """
    Retrieves a cached analysis report. Checks memory first, then disk.
    """
    if report_id in latest_analysis_cache:
        return latest_analysis_cache[report_id]
        
    cache_file = os.path.join(CACHE_DIR, f"{report_id}.json")
    if os.path.isfile(cache_file):
        try:
            with open(cache_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                latest_analysis_cache[report_id] = data
                return data
        except Exception:
            pass
            
    raise HTTPException(status_code=404, detail="Report not found or expired from cache")

@router.post("/detect-message", response_model=DetectMessageResponse)
async def detect_message_endpoint(request: DetectMessageRequest):
    """
    Dedicated endpoint for the custom-trained PyTorch LSTM SMS Spam Classifier.
    Evaluates SMS text for unsolicited spam, fraud, and scam indicators.
    Returns real model predictions with spam_score (0-100) and confidence.
    """
    service = get_sms_classifier_service()
    return service.predict(request.message)

