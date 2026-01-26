from fastapi import APIRouter

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("/")
def create_report():
    return {"status": "not_implemented"}


@router.get("/")
def list_reports():
    return {"status": "not_implemented"}


@router.get("/{report_id}")
def get_report(report_id: int):
    return {"status": "not_implemented", "report_id": report_id}


@router.patch("/{report_id}")
def update_report(report_id: int):
    return {"status": "not_implemented", "report_id": report_id}


@router.post("/{report_id}/publish")
def publish_report(report_id: int):
    return {"status": "not_implemented", "report_id": report_id}


@router.post("/{report_id}/share")
def share_report(report_id: int):
    return {"status": "not_implemented", "report_id": report_id}


@router.get("/{report_id}/export/pdf")
def export_pdf(report_id: int):
    return {"status": "not_implemented", "report_id": report_id}


@router.delete("/{report_id}")
def delete_report(report_id: int):
    return {"status": "not_implemented", "report_id": report_id}


@router.post("/generate/auto")
def generate_auto():
    return {"status": "not_implemented"}
