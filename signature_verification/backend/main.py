from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import torch
import numpy as np
from PIL import Image
import io
import json
import logging
from pathlib import Path
import sys

# Add backend and src to path
backend_path = Path(__file__).parent
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(backend_path))
sys.path.insert(0, str(src_path))

from model_loader import load_model_by_type, preload_default_model, get_device
from inference import predict_signature_batch, compute_embedding, verify_signature_pair
from config import get_model_info, get_all_model_configs

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Signature Verification API",
    description="API for signature verification using deep learning",
    version="1.0.0"
)

# Enable CORS for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Startup Event ---

@app.on_event("startup")
async def startup_event():
    """Preload model on startup for fast first inference."""
    logger.info("Preloading models...")
    preload_default_model()
    logger.info("Models ready.")

# --- Pydantic Models ---

class VerificationRequest(BaseModel):
    model_type: str
    threshold: float = 0.75

class VerificationResponse(BaseModel):
    is_genuine: bool
    confidence: float
    status: str
    threshold: float

class EnrollmentRequest(BaseModel):
    user_id: str
    model_type: str

class EnrollmentResponse(BaseModel):
    success: bool
    message: str
    embedding: Optional[List[float]] = None

class EnrollmentListResponse(BaseModel):
    user_id: str
    is_enrolled: bool
    enrollment_date: Optional[str] = None

class ModelInfoResponse(BaseModel):
    name: str
    description: str
    input_size: List[int]
    architecture: str
    default_threshold: float
    supported_formats: List[str]

# In-memory enrollment storage (in production, use a database)
enrollments: Dict[str, Dict[str, Any]] = {}

# --- Health & Utility Endpoints ---

@app.get("/health")
async def health_check():
    """Check if the API is running."""
    return {"status": "healthy", "service": "Signature Verification API"}

@app.get("/models/list")
async def list_models():
    """Get list of available models."""
    models = get_all_model_configs()
    return {
        "models": list(models.keys()),
        "count": len(models)
    }

@app.get("/models/{model_type}")
async def get_model_details(model_type: str):
    """Get details about a specific model."""
    info = get_model_info(model_type)
    if not info:
        raise HTTPException(status_code=404, detail=f"Model {model_type} not found")
    return info

# --- Verification Endpoints ---

@app.post("/verify", response_model=VerificationResponse)
async def verify_signature(
    file: UploadFile = File(...),
    model_type: str = Form("Baseline CNN"),
    threshold: float = Form(0.75)
):
    """
    Verify a signature against a trained model.
    
    Args:
        file: Signature image file (PNG, JPG, JPEG, BMP)
        model_type: Model to use for verification
        threshold: Confidence threshold (0.0-1.0)
    
    Returns:
        Verification result with confidence score
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    
    # Read image
    contents = await file.read()
    try:
        image = Image.open(io.BytesIO(contents))
        if image.mode != 'L':
            image = image.convert('L')
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid image file: {str(e)}")
    
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    
    try:
        model = load_model_by_type(model_type, device=device)
        if model is None:
            raise HTTPException(status_code=500, detail=f"Failed to load model {model_type}")
        
        prediction = predict_signature_batch([image], model, threshold=threshold, device=device)
        result = prediction[0]
        
        return VerificationResponse(
            is_genuine=result['is_genuine'],
            confidence=result['confidence'],
            status=result['status'],
            threshold=threshold
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- Enrollment Endpoints ---

@app.post("/enroll", response_model=EnrollmentResponse)
async def enroll_signature(
    user_id: str = Form(...),
    file: UploadFile = File(...),
    model_type: str = Form("Hybrid RNN")
):
    """
    Enroll a signature for a user.
    
    Args:
        user_id: Unique user identifier
        file: Signature image file
        model_type: Model to use for enrollment
    
    Returns:
        Enrollment confirmation with embedding
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    
    contents = await file.read()
    try:
        image = Image.open(io.BytesIO(contents))
        if image.mode != 'L':
            image = image.convert('L')
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid image file: {str(e)}")
    
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    
    try:
        model = load_model_by_type(model_type, device=device)
        if model is None:
            raise HTTPException(status_code=500, detail=f"Failed to load model {model_type}")
        
        embedding = compute_embedding(image, model, device=device)
        
        if embedding is None:
            raise HTTPException(status_code=500, detail="Failed to compute embedding")
        
        # Store enrollment
        enrollments[user_id] = {
            "embedding": embedding.tolist(),
            "model_type": model_type,
            "timestamp": str(np.datetime64('now'))
        }
        
        return EnrollmentResponse(
            success=True,
            message=f"Successfully enrolled signature for user {user_id}",
            embedding=embedding.tolist()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/enroll/{user_id}", response_model=EnrollmentListResponse)
async def get_enrollment_status(user_id: str):
    """
    Get enrollment status for a user.
    
    Args:
        user_id: Unique user identifier
    
    Returns:
        Enrollment status and details
    """
    is_enrolled = user_id in enrollments
    enrollment_date = None
    
    if is_enrolled:
        enrollment_date = enrollments[user_id].get("timestamp")
    
    return EnrollmentListResponse(
        user_id=user_id,
        is_enrolled=is_enrolled,
        enrollment_date=enrollment_date
    )

@app.post("/verify-against-enrollment")
async def verify_against_enrollment(
    user_id: str = Form(...),
    file: UploadFile = File(...),
    threshold: float = Form(0.75)
):
    """
    Verify a signature against a user's enrollment.
    
    Args:
        user_id: Enrolled user ID
        file: Signature image to verify
        threshold: Similarity threshold
    
    Returns:
        Verification result
    """
    if user_id not in enrollments:
        raise HTTPException(status_code=404, detail=f"No enrollment found for user {user_id}")
    
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    
    contents = await file.read()
    try:
        image = Image.open(io.BytesIO(contents))
        if image.mode != 'L':
            image = image.convert('L')
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid image file: {str(e)}")
    
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    
    try:
        enrollment_data = enrollments[user_id]
        model_type = enrollment_data.get("model_type", "Siamese Network")
        enrolled_embedding = np.array(enrollment_data["embedding"])
        
        model = load_model_by_type(model_type, device=device)
        if model is None:
            raise HTTPException(status_code=500, detail=f"Failed to load model {model_type}")
        
        # Compute embedding for verification image
        test_embedding = compute_embedding(image, model, device=device)
        
        if test_embedding is None:
            raise HTTPException(status_code=500, detail="Failed to compute embedding")
        
        # Compute similarity (cosine similarity)
        similarity = np.dot(enrolled_embedding, test_embedding) / (
            np.linalg.norm(enrolled_embedding) * np.linalg.norm(test_embedding) + 1e-8
        )
        
        # Normalize similarity to 0-1 range
        confidence = (similarity + 1) / 2
        is_genuine = confidence >= threshold
        
        return {
            "is_genuine": bool(is_genuine),
            "confidence": float(confidence),
            "status": "Verified" if is_genuine else "Not Verified",
            "similarity": float(similarity),
            "threshold": float(threshold)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/enrollments")
async def list_all_enrollments():
    """Get list of all enrollments."""
    return {
        "enrollments": list(enrollments.keys()),
        "count": len(enrollments)
    }

@app.delete("/enroll/{user_id}")
async def delete_enrollment(user_id: str):
    """Delete an enrollment."""
    if user_id not in enrollments:
        raise HTTPException(status_code=404, detail=f"No enrollment found for user {user_id}")
    
    del enrollments[user_id]
    return {"success": True, "message": f"Enrollment for {user_id} deleted"}

# --- NEW: Pair Verification Endpoint ---

@app.post("/api/verify-pair")
async def verify_pair(
    reference: UploadFile = File(..., description="Reference (genuine) signature"),
    test: UploadFile = File(..., description="Test signature to verify"),
    model_type: str = Form("Hybrid RNN"),
    threshold: float = Form(0.5)
):
    """
    Verify a test signature against a reference signature.
    
    Returns JSON with result, confidence, similarity_score,
    gradcam_heatmap (base64), and processing_time_ms.
    """
    if not reference.filename or not test.filename:
        raise HTTPException(status_code=400, detail="Both reference and test images are required")
    
    try:
        ref_content = await reference.read()
        test_content = await test.read()
        
        ref_image = Image.open(io.BytesIO(ref_content))
        test_image = Image.open(io.BytesIO(test_content))
        
        device = str(get_device())
        model = load_model_by_type(model_type, device=device)
        if model is None:
            raise HTTPException(status_code=500, detail=f"Failed to load model {model_type}")
        
        result = verify_signature_pair(
            reference_image=ref_image,
            test_image=test_image,
            model=model,
            device=device,
            threshold=threshold,
            generate_gradcam=True
        )
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Pair verification error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# --- NEW: Model Metrics Endpoint ---

@app.get("/api/model/metrics")
async def get_model_metrics():
    """
    Return the evaluation report from the last training run.
    Reads results/evaluation_report.json.
    """
    report_path = Path(__file__).parent.parent / "results" / "evaluation_report.json"
    
    if not report_path.exists():
        raise HTTPException(
            status_code=404,
            detail="No evaluation report found. Train the model first."
        )
    
    try:
        with open(report_path, 'r') as f:
            report = json.load(f)
        return report
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading report: {e}")


@app.get("/api/model/gpu-status")
async def gpu_status():
    """Return GPU availability and status."""
    info = {
        "cuda_available": torch.cuda.is_available(),
        "device": str(get_device()),
    }
    if torch.cuda.is_available():
        info["gpu_name"] = torch.cuda.get_device_name(0)
        info["gpu_memory_total_gb"] = round(torch.cuda.get_device_properties(0).total_memory / (1024**3), 2)
        info["gpu_memory_allocated_gb"] = round(torch.cuda.memory_allocated(0) / (1024**3), 2)
    return info


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
