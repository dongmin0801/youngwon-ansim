from fastapi import APIRouter, Depends, HTTPException

from app.deps import Context, ctx, require_service

router = APIRouter(prefix="/api")


def _brief(s: dict) -> dict:
    return {"id": s["id"], "name": s["name"], "easy_name": s["easy_name"], "blocks": s["blocks"],
            "kind": s["kind"]}


@router.get("/services")
def services_by_concern(c: Context = Depends(ctx)):
    groups = []
    for concern in c.data.concerns:
        members = [s for s in c.data.services.values() if s["concerns"].get(concern["id"], 0) > 0]
        if members:
            members.sort(key=lambda s: (-s["concerns"][concern["id"]], s["id"]))
            groups.append({"concern_id": concern["id"], "label": concern["label"],
                           "services": [_brief(s) for s in members]})
    return groups


@router.get("/services/{service_id}")
def service_detail(service_id: str, c: Context = Depends(ctx)):
    s = require_service(c, service_id)
    banks = sorted(bank for bank, sid in c.data.guides if sid == service_id)
    return {k: v for k, v in s.items() if not k.startswith("_")} | {"guide_banks": banks}


@router.get("/services/{service_id}/guide/banks")
def guide_banks(service_id: str, c: Context = Depends(ctx)):
    require_service(c, service_id)
    return sorted(bank for bank, sid in c.data.guides if sid == service_id)


@router.get("/services/{service_id}/guide")
def guide(service_id: str, bank: str, c: Context = Depends(ctx)):
    require_service(c, service_id)
    g = c.data.guides.get((bank, service_id))
    if g is None:
        raise HTTPException(404, "이 은행의 신청 안내는 아직 준비 중이에요. 은행 앱이나 고객센터에서 확인해 주세요.")
    return {k: v for k, v in g.items() if not k.startswith("_")}


@router.get("/emergency")
def emergency(c: Context = Depends(ctx)):
    return {k: v for k, v in c.data.emergency.items() if k != "triggers"}
