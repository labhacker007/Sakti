from fastapi import APIRouter

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


@router.get("/documents")
def list_documents():
    return {"status": "not_implemented"}


@router.post("/documents")
def upload_document():
    return {"status": "not_implemented"}


@router.post("/documents/url")
def add_url():
    return {"status": "not_implemented"}


@router.delete("/documents/{doc_id}")
def delete_document(doc_id: int):
    return {"status": "not_implemented", "doc_id": doc_id}


@router.post("/search")
def semantic_search():
    return {"status": "not_implemented"}
