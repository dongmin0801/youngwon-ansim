"""조회 화면 해석. 화면에 보이는 기관 종류와 개수만 쉬운 말로 읽어 준다.
번호·이름은 내보내지 않고, 사기인지 안전한지는 판정하지 않는다. 판단은 사용자가 질문에 답하며 한다."""
import re
from dataclasses import dataclass, field

from app.core.safety import sanitize

NEUTRAL_SUMMARY = "화면에서 읽은 항목이에요. 이 중에 내가 모르는 항목이 있는지 직접 확인해 주세요."
NO_AI_SUMMARY = "아래 질문에 답하면서 조회 화면을 직접 확인해 주세요."
PRIVACY_NOTICE = "올린 화면은 분석 후 바로 지웠어요. 저장하지 않아요."
MAX_ITEMS = 20

SYSTEM_PROMPT = """너는 사용자가 올린 조회 결과 화면(내 명의 휴대폰 현황, 내 계좌 목록, 본인인증 사이트 목록)을
정리하는 도우미다. JSON만 출력한다: {"is_lookup": true|false, "items": ["기관 종류 개수단위", ...]}
규칙:
- is_lookup: 화면이 위와 같은 조회 결과 목록이면 true, 앱 첫 화면·광고·다른 화면이면 false.
- 각 항목은 정확히 이 형식이다: "<기관 이름 한 단어> <종류> <숫자><대|개|곳>"
- 종류는 다음 중에서만 고른다: 휴대폰, 회선, 입출금 계좌, 예금·적금 계좌, 외화 계좌, 대출 계좌, 증권 계좌, 사이트
- 같은 기관·종류는 합쳐서 개수로 쓴다. 예: "KT 휴대폰 1대", "KB국민은행 예금·적금 계좌 2개", "쇼핑몰A 사이트 1곳"
- 상품 이름, 전화번호, 계좌번호, 잔액, 사람 이름, 설명 문장은 절대 쓰지 않는다.
- 사기인지, 안전한지 판단하지 않는다."""

# 형식에 맞는 항목만 남긴다(허용 목록 방식). 이름이나 설명 문장은 형식에 맞지 않아 자동으로 빠진다.
_KNOWN_INSTITUTION = re.compile(
    r"(SKT|SK텔레콤|KT|LG\s?U\+|LG유플러스|알뜰폰|은행|저축은행|증권|카드|캐피탈|농협|수협|신협|새마을금고|"
    r"우체국|산림조합|토스|카카오뱅크|케이뱅크)")
_ITEM = re.compile(
    r"^(?P<inst>[0-9A-Za-z가-힣+&·]{1,15}|LG U\+)\s(?P<kind>휴대폰|회선|유심|태블릿|입출금 계좌|예금 계좌|적금 계좌|"
    r"예금·적금 계좌|외화 계좌|대출 계좌|증권 계좌|계좌|사이트)\s(?P<n>[1-9]\d?)(?P<unit>대|개|곳)$")
# 화면의 묶음 이름을 정해진 종류로 바꾼다 (예: KB 전체계좌조회의 '예금·적금', '외화·골드')
_KIND_ALIASES = [
    (re.compile(r"\s예금\s?[/·ㆍ]\s?적금(\s계좌)?\s"), " 예금·적금 계좌 "),
    (re.compile(r"\s외화\s?[/·ㆍ]\s?골드(\s계좌)?\s"), " 외화 계좌 "),
]
_SITE_KINDS = {"사이트"}
_PERSON_SUFFIX = re.compile(r"(님|씨|고객|명의)$")


@dataclass
class Interpretation:
    items: list[str] = field(default_factory=list)
    summary: str = NEUTRAL_SUMMARY


def _clean_item(item: str) -> str | None:
    text = " " + " ".join(item.split()) + " "
    for pattern, repl in _KIND_ALIASES:
        text = pattern.sub(repl, text)
    m = _ITEM.match(text.strip())
    if not m:
        return None
    inst, kind = m.group("inst"), m.group("kind")
    if _PERSON_SUFFIX.search(inst):
        return None
    if kind not in _SITE_KINDS and not _KNOWN_INSTITUTION.search(inst):
        return None  # 휴대폰·계좌는 알려진 통신사·금융회사 이름일 때만 남긴다
    return f"{inst} {kind} {m.group('n')}{m.group('unit')}"


NOT_LOOKUP_SUMMARY = ("조회 결과 화면이 아닌 것 같아요. 내계좌한눈에 같은 조회 서비스에서 나온 목록 화면을 올려 주세요. "
                      "아래 질문에 답하면서 직접 확인해도 돼요.")
FILTERED_SUMMARY = ("조회 화면은 맞지만, 안전하게 보여 줄 수 있는 형식으로 정리하지 못했어요. "
                    "아래 질문에 답하면서 조회 화면을 직접 확인해 주세요.")


def _summary(count: int, is_lookup: bool | None = None) -> str:
    # 요약은 LLM 문장을 쓰지 않고 항상 직접 만든다(이름·판정 문구가 섞일 여지를 없앤다).
    if count == 0 and is_lookup is False:
        return NOT_LOOKUP_SUMMARY
    if count == 0 and is_lookup is True:
        return FILTERED_SUMMARY
    if count == 0:
        return "화면에서 정리할 항목을 찾지 못했어요. 아래 질문에 답하면서 조회 화면을 직접 확인해 주세요."
    return f"화면에서 {count}개 항목을 읽었어요. 이 중에 내가 모르는 항목이 있는지 직접 확인해 주세요."


def demo_interpretation(items: list[str]) -> Interpretation:
    """데모 모드: 미리 정해 둔 항목을 실제 해석과 같은 형식 검사를 거쳐 돌려준다."""
    cleaned = [c for c in (_clean_item(i) for i in items) if c]
    return Interpretation(cleaned, _summary(len(cleaned)))


def interpret(image: bytes, mime: str, service: dict, llm, whitelist: list[str]) -> Interpretation:
    result = llm.complete_json(SYSTEM_PROMPT, f"[조회 서비스]\n{service['name']}", image=(image, mime))
    raw = result.get("items") if isinstance(result, dict) else None
    items: list[str] = []
    if isinstance(raw, list):
        for item in raw[:MAX_ITEMS]:
            if isinstance(item, str):
                cleaned = _clean_item(item)
                if cleaned and cleaned not in items:
                    items.append(sanitize(cleaned, whitelist))
    is_lookup = result.get("is_lookup") if isinstance(result, dict) else None
    return Interpretation(items, _summary(len(items), is_lookup if isinstance(is_lookup, bool) else None))
