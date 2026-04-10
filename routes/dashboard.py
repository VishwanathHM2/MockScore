from fastapi import APIRouter, HTTPException
from models.schemas import DashboardStats
from services.interview_service import get_dashboard, delete_interview

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/", response_model=DashboardStats)
async def dashboard():
    try:
        return await get_dashboard()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{session_id}")
async def delete_session(session_id: str):
    try:
        await delete_interview(session_id)
        return {"message": "Interview deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
