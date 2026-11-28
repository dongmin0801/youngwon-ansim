"""조회 화면 해석. 화면에 보이는 기관 종류와 개수만 쉬운 말로 읽어 준다.
번호·이름은 내보내지 않고, 사기인지 안전한지는 판정하지 않는다. 판단은 사용자가 질문에 답하며 한다."""
import re
from dataclasses import dataclass, field

from app.core.safety import sanitize

NEUTRAL_SUMMARY = "화면에서 읽은 항목이에요. 이 중에 내가 모르는 항목이 있는지 직접 확인해 주세요."
NO_AI_SUMMARY = "아래 질문에 답하면서 조회 화면을 직접 확인해 주세요."
PRIVACY_NOTICE = "올린 화면은 분석 후 바로 지웠어요. 저장하지 않아요."
MAX_ITEMS = 20
MAX_ITEM_LEN = 60

SYSTEM_PROMPT = """너는 사용자가 올린 조회 결과 화면(내 명의 휴대폰 현황, 내 계좌 목록, 본인인증 사이트 목록)을
쉬운 말로 읽어 주는 도우미다. JSON만 출력한다: {"items": ["기관 이름과 종류와 개수", ...], "summary": "한두 문장"}
규칙:
- 전화번호, 계좌번호, 주민번호, 사람 이름은 절대 쓰지 않는다. 기관 이름, 종류, 개수만 쓴다. 예: "KT 휴대폰 1대", "○○은행 입출금 계좌 2개"
- 사기인지, 안전한지, 정상인지 판단하지 않는다. 보이는 것만 정리한다.
- 화면이 조회 결과가 아니면 items를 빈 배열로 둔다."""

_DIGIT_RUN = re.compile(r"\d[\d\- ]{2,}\d")
_VERDICT = re.compile(r"사기|안전|정상|문제\s?없|의심|피해")


@dataclass
class Interpretation:
    items: list[str] = field(default_factory=list)
    summary: str = NEUTRAL_SUMMARY


def _strip_numbers(text: str) -> str:
    # 4자리 이상 이어진 숫자(하이픈·공백 포함)는 지운다. "1대", "2개" 같은 개수는 남긴다.
    def repl(m: re.Match) -> str:
        return "" if sum(ch.isdigit() for ch in m.group(0)) >= 4 else m.group(0)
    return " ".join(_DIGIT_RUN.sub(repl, text).split())


def interpret(image: bytes, mime: str, service: dict, llm, whitelist: list[str]) -> Interpretation:
    result = llm.complete_json(SYSTEM_PROMPT, f"[조회 서비스]\n{service['name']}", image=(image, mime))
    if not isinstance(result, dict):
        return Interpretation()
    raw_items = result.get("items")
    items: list[str] = []
    if isinstance(raw_items, list):
        for item in raw_items[:MAX_ITEMS]:
            if isinstance(item, str):
                cleaned = sanitize(_strip_numbers(item), whitelist)[:MAX_ITEM_LEN]
                if cleaned and not _VERDICT.search(cleaned):
                    items.append(cleaned)
    summary = result.get("summary")
    if not isinstance(summary, str) or not summary.strip() or _VERDICT.search(summary):
        summary = NEUTRAL_SUMMARY
    else:
        summary = sanitize(_strip_numbers(summary), whitelist)
    return Interpretation(items, summary)
