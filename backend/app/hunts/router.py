from fastapi import APIRouter

router = APIRouter(prefix="/hunts", tags=["hunts"])


@router.post("/generate")
def generate_hunt():
    return {"status": "not_implemented"}


@router.get("/")
def list_hunts():
    return {"status": "not_implemented"}


@router.get("/{hunt_id}")
def get_hunt(hunt_id: int):
    return {"status": "not_implemented", "hunt_id": hunt_id}


@router.post("/{hunt_id}/execute")
def execute_hunt(hunt_id: int):
    return {"status": "not_implemented", "hunt_id": hunt_id}


@router.get("/{hunt_id}/executions")
def list_executions(hunt_id: int):
    return {"status": "not_implemented", "hunt_id": hunt_id}


@router.patch("/{hunt_id}")
def update_hunt(hunt_id: int):
    return {"status": "not_implemented", "hunt_id": hunt_id}


@router.delete("/{hunt_id}")
def delete_hunt(hunt_id: int):
    return {"status": "not_implemented", "hunt_id": hunt_id}


@router.post("/batch")
def batch_generate():
    return {"status": "not_implemented"}


@router.post("/preview-query")
def preview_query():
    return {"status": "not_implemented"}


@router.get("/stats")
def hunt_stats():
    return {"status": "not_implemented"}


@router.get("/articles/reviewed")
def reviewed_articles():
    return {"status": "not_implemented"}
