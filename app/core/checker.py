"""질문형 현황 점검. 사용자의 '예/아니오' 답으로 해야 할 일을 정리한다. 사기 여부는 판정하지 않는다."""
from dataclasses import dataclass, field

from app.core.recommender import recommend
from app.data_loader import AppData

NOTHING_FOUND = "확인한 범위에서 이상한 항목은 없어요. 앞으로를 위해 예방 설정을 켜 두면 좋아요."
FOUND = "모르는 항목이 있다면 아래 순서대로 확인해 주세요. 정확한 내용은 해당 기관에서 확인할 수 있어요."


@dataclass
class CheckResult:
    found: bool
    message: str
    actions: list[str] = field(default_factory=list)
    suggested: list[str] = field(default_factory=list)


def evaluate(service: dict, answers: dict[str, bool], data: AppData) -> CheckResult:
    actions = [q["if_yes"] for q in service["check_questions"] if answers.get(q["id"]) is True]
    concerns = [c for c, v in service["concerns"].items() if v >= 2]
    suggested = [item["id"] for item in recommend(data, concerns).now]
    if actions:
        return CheckResult(True, FOUND, actions, suggested)
    return CheckResult(False, NOTHING_FOUND, [], suggested)
