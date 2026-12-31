from fastapi import FastAPI
from backend.app.api.v1.endpoints import health,documents
from backend.app.database.database import Base, engine

# Import models before creating tables
from backend.app.models.document import Document

Base.metadata.create_all(bind=engine)

app = FastAPI( title="Enterprise AI Intelligence Platform",
    description="Enterprise document intelligence and AI automation platform",
    version="1.0.0")

app.include_router(health.router, prefix="/api/v1")
app.include_router(documents.router, prefix="/api/v1/documents")

@app.get("/")
def root():
    return {"message": "Enterprise AI Intelligence Platform API! is running!"}