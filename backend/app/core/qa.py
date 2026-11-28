"""근거 기반 질의응답. 답은 검수된 서비스 데이터 안에서만 나온다."""
import json
from dataclasses import dataclass, field

from app.core.safety import sanitize

NOT_FOUND_TEXT = "확인되지 않은 내용이에요. 정확한 내용은 금융회사 고객센터나 공식 사이트에서 확인해 주세요."
WRAP_UP_TEXT = ("같은 내용을 여러 번 확인하셨어요. 지금까지 확인한 내용이면 충분해요. "
                "더 궁금한 점은 금융회사 고객센터(또는 1332)에 물어보시면 가장 정확해요.")
NOT_FOUND_MARK = "NOT_FOUND"

SYSTEM_PROMPT = f"""너는 금융사기 보호 서비스를 쉬운 말로 설명하는 안내원이다.
규칙:
1. 아래 [자료]에 있는 내용으로만 답한다. 자료에 없으면 다른 말 없이 {NOT_FOUND_MARK} 라고만 답한다.
2. 중학생도 이해할 쉬운 말로 3문장 이내로 답한다.
3. 송금, 인증번호, 비밀번호, 계좌번호를 요구하거나 입력하라고 하지 않는다.
4. "100% 안전" 같은 과장된 표현을 쓰지 않는다.
5. 불안해하는 사용자에게 차분하게, 할 수 있는 행동 중심으로 말한다."""


@dataclass
class QAResult:
    text: str
    found: bool
    sources: list[dict] = field(default_factory=list)


def _faq_match(question: str, services: list[dict]) -> tuple[dict, dict] | None:
    compact = "".join(question.split())
    best, best_hits = None, 0
    for svc in services:
        for item in svc["faq"]:
            words = item.get("keywords", [])
            hits = sum(1 for w in words if w in compact)
            matched = words and (hits == len(words) or hits >= 2)
            if matched and hits > best_hits:
                best, best_hits = (svc, item), hits
    return best


def _context(services: list[dict]) -> str:
    keep = ("name", "easy_name", "blocks", "apply_where", "how_to_release", "downsides", "faq")
    return json.dumps([{k: s[k] for k in keep} for s in services], ensure_ascii=False)


def answer(question: str, service: dict | None, llm, all_services: list[dict] | None = None,
           whitelist: list[str] | None = None) -> QAResult:
    pool = [service] if service else (all_services or [])
    whitelist = whitelist or []
    sources = [src for s in pool for src in s["sources"]][:3]

    if llm is not None and llm.enabled and pool:
        text = llm.complete(SYSTEM_PROMPT, f"[자료]\n{_context(pool)}\n\n[질문]\n{question}")
        if text is not None:
            if NOT_FOUND_MARK in text:
                return QAResult(NOT_FOUND_TEXT, False)
            return QAResult(sanitize(text.strip(), whitelist), True, sources)

    hit = _faq_match(question, pool)
    if hit:
        svc, item = hit
        return QAResult(sanitize(item["a"], whitelist), True, svc["sources"][:3])
    return QAResult(NOT_FOUND_TEXT, False)
