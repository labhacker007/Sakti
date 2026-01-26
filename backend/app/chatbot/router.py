from fastapi import APIRouter

router = APIRouter(prefix="/chatbot", tags=["chatbot"])


@router.post("/message")
def send_message():
    return {"status": "not_implemented"}


@router.get("/history")
def get_history():
    return {"status": "not_implemented"}


@router.delete("/history")
def clear_history():
    return {"status": "not_implemented"}
