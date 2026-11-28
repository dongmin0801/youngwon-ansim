"""자유 서술을 걱정 유형으로 분류하고 긴급 상황을 판별한다.

규칙을 먼저 본다. LLM이 놓쳐도 "돈을 보냈어요" 같은 명백한 긴급 상황은 반드시 잡기 위해서다.
"""
from dataclasses import dataclass, field

from app.data_loader import AppData

KEYWORDS = {
    "identity": ["대출", "명의", "통장", "계좌개설", "카드론"],
    "transfer": ["송금", "보내", "이체", "입금"],
    "hacking": ["해킹", "빠져", "털", "원격"],
    "call": ["전화", "통화"],
    "sms": ["문자", "링크", "카톡", "메시지"],
    "leaked": ["유출", "개인정보"],
}

SYSTEM_PROMPT = """너는 금융사기 보호 안내 앱의 분류기다. 사용자의 글을 읽고 JSON만 출력한다.
형식: {"concern_ids": [...], "is_emergency": true|false}
concern_ids는 다음 중에서만 고른다: identity(명의도용 대출·계좌), transfer(속아서 송금),
hacking(해킹·원격제어), call(수상한 전화), sms(수상한 문자·링크), leaked(개인정보 유출).
is_emergency는 이미 돈을 보냈거나, 링크를 눌렀거나, 앱을 설치했거나, 지금 누군가의 지시를 받고 있으면 true다.
걱정만 하는 경우는 false다. 설명 없이 JSON만 출력한다."""


@dataclass
class Classification:
    concern_ids: list[str] = field(default_factory=list)
    is_emergency: bool = False


def _compact(text: str) -> str:
    return "".join(text.split())


def is_emergency_by_rule(text: str, triggers: list[str]) -> bool:
    compact = _compact(text)
    return any(t in compact for t in triggers)


def _keyword_concerns(text: str) -> list[str]:
    compact = _compact(text)
    return [cid for cid, words in KEYWORDS.items() if any(w in compact for w in words)]


def classify(text: str, data: AppData, llm) -> Classification:
    known = {c["id"] for c in data.concerns} - {"unsure", "emergency"}
    emergency = is_emergency_by_rule(text, data.emergency["triggers"])
    concern_ids: list[str] = []

    if llm is not None and getattr(llm, "enabled", False):
        result = llm.complete_json(SYSTEM_PROMPT, text)
        if isinstance(result, dict):
            raw = result.get("concern_ids") or []
            concern_ids = [c for c in raw if isinstance(c, str) and c in known]
            emergency = emergency or result.get("is_emergency") is True

    if not concern_ids:
        concern_ids = _keyword_concerns(text)
    return Classification(concern_ids=concern_ids, is_emergency=emergency)
