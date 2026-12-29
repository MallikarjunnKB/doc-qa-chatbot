"""Creates the web app and plugs in the routers."""

from fastapi import FastAPI
from app.api.routes import health, ask, documents

app = FastAPI(title="Doc Q&A Chatbot")

#Take all the endpoints registered in health.router and add them to my main application
app.include_router(health.router)
app.include_router(ask.router)
app.include_router(documents.router)
