from fastapi import FastAPI, UploadFile, File, Form, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import APIKeyHeader
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from contextlib import asynccontextmanager

from app.config import get_settings, Settings
from app.services.parser import parse_file
from app.services.ai_engine import generate_summary
from app.services.mailer import send_email

import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

limiter = Limiter(key_func=get_remote_address)

ALLOWED_EXTENSIONS = {".csv", ".xlsx"}
API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Sales Insight Automator starting up")
    yield
    logger.info("Sales Insight Automator shutting down")


app = FastAPI(
    title="Sales Insight Automator API",
    description="Upload sales data files and receive AI-generated summaries via email.",
    version="1.0.0",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


def get_config() -> Settings:
    return get_settings()


async def verify_api_key(
    api_key: str = Depends(API_KEY_HEADER),
    settings: Settings = Depends(get_config),
) -> str:
    if not settings.api_key:
        return "no-auth"
    if api_key != settings.api_key:
        raise HTTPException(status_code=403, detail="Invalid API key")
    return api_key


app.add_middleware(
    CORSMiddleware,
    allow_origins=[get_settings().frontend_url, "http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "Sales Insight Automator"}


@app.post("/api/analyze", tags=["Analysis"], summary="Upload sales data and send AI summary via email")
@limiter.limit("10/minute")
async def analyze_sales_data(
    request: Request,
    file: UploadFile = File(..., description="CSV or XLSX sales data file"),
    email: str = Form(..., description="Recipient email address"),
    _api_key: str = Depends(verify_api_key),
    settings: Settings = Depends(get_config),
):
    """
    Upload a .csv or .xlsx sales data file and receive an AI-generated
    executive summary sent to the provided email address.
    """
    import os
    from email_validator import validate_email, EmailNotValidError

    # Validate email
    try:
        validate_email(email, check_deliverability=False)
    except EmailNotValidError:
        raise HTTPException(status_code=422, detail="Invalid email address")

    # Validate file extension
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"File type '{ext}' not allowed. Use .csv or .xlsx")

    # Validate file size
    contents = await file.read()
    max_bytes = settings.max_file_size_mb * 1024 * 1024
    if len(contents) > max_bytes:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.max_file_size_mb}MB limit")

    # Parse file
    try:
        data_summary = parse_file(contents, ext)
    except Exception as e:
        logger.error(f"Parse error: {e}")
        raise HTTPException(status_code=400, detail=f"Failed to parse file: {str(e)}")

    # Generate AI summary
    try:
        ai_summary = await generate_summary(data_summary, settings)
    except Exception as e:
        logger.error(f"AI engine error: {e}")
        raise HTTPException(status_code=502, detail="AI summary generation failed")

    # Send email
    try:
        await send_email(email, ai_summary, settings)
    except Exception as e:
        logger.error(f"Email error: {e}")
        raise HTTPException(status_code=502, detail="Failed to send email")

    return {
        "status": "success",
        "message": f"Summary sent to {email}",
        "summary_preview": ai_summary[:500] + "..." if len(ai_summary) > 500 else ai_summary,
    }
