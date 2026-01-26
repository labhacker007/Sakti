from fastapi import APIRouter

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/")
def list_users():
    return {"status": "not_implemented"}


@router.get("/{user_id}")
def get_user(user_id: int):
    return {"status": "not_implemented", "user_id": user_id}


@router.post("/")
def create_user():
    return {"status": "not_implemented"}


@router.patch("/{user_id}")
def update_user(user_id: int):
    return {"status": "not_implemented", "user_id": user_id}


@router.delete("/{user_id}")
def delete_user(user_id: int):
    return {"status": "not_implemented", "user_id": user_id}


@router.get("/my-permissions")
def my_permissions():
    return {"status": "not_implemented"}


@router.get("/available-roles")
def available_roles():
    return {"status": "not_implemented"}


@router.post("/switch-role")
def switch_role():
    return {"status": "not_implemented"}


@router.post("/restore-role")
def restore_role():
    return {"status": "not_implemented"}


@router.get("/feeds/")
def list_user_feeds():
    return {"status": "not_implemented"}


@router.post("/feeds/")
def create_user_feed():
    return {"status": "not_implemented"}
