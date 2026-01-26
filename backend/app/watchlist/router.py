from fastapi import APIRouter

router = APIRouter(prefix="/watchlist", tags=["watchlist"])


@router.get("/")
def list_keywords():
    return {"status": "not_implemented"}


@router.post("/")
def add_keyword():
    return {"status": "not_implemented"}


@router.delete("/{keyword_id}")
def delete_keyword(keyword_id: int):
    return {"status": "not_implemented", "keyword_id": keyword_id}


@router.patch("/{keyword_id}")
def toggle_keyword(keyword_id: int):
    return {"status": "not_implemented", "keyword_id": keyword_id}


@router.post("/refresh")
def refresh_scan():
    return {"status": "not_implemented"}
