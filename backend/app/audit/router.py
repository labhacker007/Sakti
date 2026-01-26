from fastapi import APIRouter

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("/")
def list_events():
    return {"status": "not_implemented"}


@router.get("/{event_id}")
def get_event(event_id: int):
    return {"status": "not_implemented", "event_id": event_id}
