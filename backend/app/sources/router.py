from fastapi import APIRouter

router = APIRouter(prefix="/sources", tags=["sources"])


@router.get("/")
def list_sources():
    return {"status": "not_implemented"}


@router.post("/")
def create_source():
    return {"status": "not_implemented"}


@router.patch("/{source_id}")
def update_source(source_id: int):
    return {"status": "not_implemented", "source_id": source_id}


@router.delete("/{source_id}")
def delete_source(source_id: int):
    return {"status": "not_implemented", "source_id": source_id}


@router.post("/{source_id}/ingest")
def ingest_source(source_id: int):
    return {"status": "not_implemented", "source_id": source_id}


@router.post("/ingest-all")
def ingest_all():
    return {"status": "not_implemented"}


@router.get("/stats/summary")
def stats_summary():
    return {"status": "not_implemented"}


@router.get("/refresh/system")
def get_refresh_system():
    return {"status": "not_implemented"}


@router.put("/refresh/system")
def update_refresh_system():
    return {"status": "not_implemented"}
