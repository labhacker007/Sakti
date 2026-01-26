from fastapi import APIRouter

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login")
def login():
    return {"status": "not_implemented"}


@router.post("/register")
def register():
    return {"status": "not_implemented"}


@router.post("/refresh")
def refresh():
    return {"status": "not_implemented"}


@router.get("/me")
def me():
    return {"status": "not_implemented"}


@router.post("/logout")
def logout():
    return {"status": "not_implemented"}
