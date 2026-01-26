from fastapi import APIRouter

router = APIRouter(prefix="/connectors", tags=["connectors"])


@router.get("/")
def list_connectors():
    return {"status": "not_implemented"}


@router.post("/")
def create_connector():
    return {"status": "not_implemented"}


@router.patch("/{connector_id}")
def update_connector(connector_id: int):
    return {"status": "not_implemented", "connector_id": connector_id}


@router.delete("/{connector_id}")
def delete_connector(connector_id: int):
    return {"status": "not_implemented", "connector_id": connector_id}


@router.post("/{connector_id}/test")
def test_connector(connector_id: int):
    return {"status": "not_implemented", "connector_id": connector_id}
