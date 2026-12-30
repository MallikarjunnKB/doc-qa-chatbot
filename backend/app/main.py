"""Creates the web app and plugs in the routers."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import health, ask, documents
from app.config import settings

app = FastAPI(title="Doc Q&A Chatbot")

#Take all the endpoints registered in health.router and add them to my main application
app.include_router(health.router)
app.include_router(ask.router)
app.include_router(documents.router)

app.add_middleware(CORSMiddleware,
                   allow_origins=settings.cors_origins,
                   allow_methods=["GET", "POST", "DELETE"],
                   allow_headers=["Content-Type", "X-Demo-User"]
                   )
