from fastapi import APIRouter

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/dashboard")
def dashboard_metrics():
    return {"status": "not_implemented"}


@router.post("/report")
def generate_report():
    return {"status": "not_implemented"}


@router.get("/mitre-csv")
def export_mitre_csv():
    return {"status": "not_implemented"}
