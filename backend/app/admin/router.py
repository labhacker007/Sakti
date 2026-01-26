from fastapi import APIRouter

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/settings")
def settings():
    return {"status": "not_implemented"}


@router.get("/stats")
def stats():
    return {"status": "not_implemented"}


@router.get("/genai/status")
def genai_status():
    return {"status": "not_implemented"}


@router.get("/genai/models")
def genai_models():
    return {"status": "not_implemented"}


@router.post("/genai/test")
def genai_test():
    return {"status": "not_implemented"}


@router.get("/rbac/matrix")
def rbac_matrix():
    return {"status": "not_implemented"}


@router.put("/rbac/roles/{role}/permissions")
def update_role_permissions(role: str):
    return {"status": "not_implemented", "role": role}


@router.get("/rbac/pages/role/{role}")
def page_access(role: str):
    return {"status": "not_implemented", "role": role}
