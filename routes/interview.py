from fastapi import APIRouter, HTTPException
from models.schemas import (
    StartInterviewRequest, StartInterviewResponse,
    SubmitAnswerRequest, SubmitAnswerResponse,
    InterviewDetail
)
from services.interview_service import (
    start_interview, submit_answer, get_interview_detail, finish_interview
)

router = APIRouter(prefix="/api/interview", tags=["interview"])


@router.post("/start", response_model=StartInterviewResponse)
async def start(req: StartInterviewRequest):
    try:
        return await start_interview(req)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start interview: {str(e)}")


@router.post("/answer", response_model=SubmitAnswerResponse)
async def answer(req: SubmitAnswerRequest):
    try:
        return await submit_answer(req)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process answer: {str(e)}")


@router.post("/end/{session_id}")
async def end(session_id: str):
    try:
        await finish_interview(session_id)
        return {"message": "Interview ended successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/detail/{session_id}", response_model=InterviewDetail)
async def detail(session_id: str):
    try:
        return await get_interview_detail(session_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
