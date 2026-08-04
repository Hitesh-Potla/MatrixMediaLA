from fastapi import FastAPI, HTTPException
import os

from models import LeadRequest, LeadResponse
from core import process_single_lead

app = FastAPI(
    title="Matrix Media CRM Pipeline",
    description="API for processing leads and generating personalized emails.",
    version="1.0.0"
)

# Load expertise content on startup
EXPERTISE_FILE = "expertise.txt"
if os.path.exists(EXPERTISE_FILE):
    with open(EXPERTISE_FILE, "r") as f:
        EXPERTISE_CONTENT = f.read()
else:
    EXPERTISE_CONTENT = ""

@app.post("/process-lead", response_model=LeadResponse)
def process_lead(request: LeadRequest) -> LeadResponse:
    """
    Process a single lead to extract company profile and curate a personalized email.
    """
    try:
        response = process_single_lead(request, EXPERTISE_CONTENT)
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
