"""Health check endpoint."""

from fastapi import APIRouter

router = APIRouter()

#This is a Python decorator. It tells FastAPI:
#"When someone sends an HTTP GET request to /health, execute the function immediately below this decorator."
@router.get("/health")
def health():
    return {"status": "ok"}

"""
What is the difference between FastAPI and APIRouter?
- FastAPI creates the actual web application = Your complete application.
- APIRouter groups related endpoints = A collection of routes that you can plug into that application.
"""