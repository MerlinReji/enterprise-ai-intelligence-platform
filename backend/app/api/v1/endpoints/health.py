from fastapi import APIRouter

router = APIRouter()

@router.get("/health")
def health_check():
    return{
        "status": "healthy",
        "message": "The API is running smoothly.",
        "version": "1.0.0"
    }