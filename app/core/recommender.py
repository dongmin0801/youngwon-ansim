"""규칙 기반 추천. 같은 입력이면 항상 같은 결과가 나온다 (LLM 사용 안 함)."""
from dataclasses import dataclass, field

from app.data_loader import AppData

NOW_THRESHOLD = 12
NOW_MAX = 3
NOT_NEEDED_WHY = "지금 걱정하시는 부분과는 관련이 적어요. 필요해지면 언제든 다시 볼 수 있어요."


@dataclass
class Recommendation:
    now: list[dict] = field(default_factory=list)
    later: list[dict] = field(default_factory=list)
    not_needed: list[dict] = field(default_factory=list)
    checks: list[dict] = field(default_factory=list)


PREVENT_KINDS = ("prevent", "both")
CHECK_KINDS = ("check", "both")


def _check_item(service: dict) -> dict:
    return {"id": service["id"], "name": service["name"], "easy_name": service["easy_name"],
            "check_how": service["check_how"]}


def _checks(data: AppData, concern_ids: list[str]) -> list[dict]:
    pool = [s for _, s in sorted(data.services.items()) if s["kind"] in CHECK_KINDS]
    if not concern_ids:
        return [_check_item(s) for s in pool]
    scored = [(max((s["concerns"].get(c, 0) for c in concern_ids), default=0), s) for s in pool]
    scored = [x for x in scored if x[0] > 0]
    scored.sort(key=lambda x: (-x[0], x[1]["id"]))
    return [_check_item(s) for _, s in scored]


def _score(service: dict, concern_ids: list[str]) -> int | None:
    match = max((service["concerns"].get(c, 0) for c in concern_ids), default=0)
    if match == 0:
        return None
    penalty = 2 if service["cost"] > 0 else 0
    return match * 3 + service["effect"] * 2 - service["difficulty"] - penalty


def _top_concern(service: dict, concern_ids: list[str]) -> str | None:
    matched = [(service["concerns"].get(c, 0), c) for c in concern_ids]
    matched = [m for m in matched if m[0] > 0]
    return max(matched, key=lambda m: (m[0], m[1]))[1] if matched else None


def _item(data: AppData, service: dict, concern_ids: list[str]) -> dict:
    top = _top_concern(service, concern_ids)
    reason = (f"'{data.concern_label(top)}' 걱정에 직접 도움이 돼요." if top
              else "누구에게나 기본으로 권하는 보호 장치예요.")
    return {
        "id": service["id"],
        "name": service["name"],
        "easy_name": service["easy_name"],
        "reason": reason,
        "downside": service["downsides"][0] if service["downsides"] else None,
    }


def recommend(data: AppData, concern_ids: list[str]) -> Recommendation:
    real = [c for c in concern_ids if c not in ("unsure", "emergency")]
    if not real:
        now_ids = data.basic_set[:NOW_MAX]
        rest = [s for sid, s in sorted(data.services.items())
                if sid not in now_ids and s["kind"] in PREVENT_KINDS]
        return Recommendation(
            now=[_item(data, data.services[sid], []) for sid in now_ids],
            later=[_item(data, s, []) for s in rest],
            checks=_checks(data, []),
        )

    scored = [(s, _score(s, real)) for _, s in sorted(data.services.items()) if s["kind"] in PREVENT_KINDS]
    relevant = sorted([x for x in scored if x[1] is not None], key=lambda x: (-x[1], x[0]["id"]))
    now = [s for s, sc in relevant if sc >= NOW_THRESHOLD][:NOW_MAX]
    if not now and relevant:
        now = [relevant[0][0]]
    later = [s for s, _ in relevant if s not in now]
    return Recommendation(
        now=[_item(data, s, real) for s in now],
        later=[_item(data, s, real) for s in later],
        not_needed=[{"id": s["id"], "name": s["name"], "easy_name": s["easy_name"], "why": NOT_NEEDED_WHY}
                    for s, sc in scored if sc is None],
        checks=_checks(data, real),
    )
