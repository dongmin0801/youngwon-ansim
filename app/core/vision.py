"""스크린샷이 신청 가이드의 몇 단계인지 고른다.
LLM은 단계 번호만 고르고, 안내 문장은 항상 검수된 가이드 데이터에서 가져온다."""
import json
import re
from dataclasses import dataclass

MIN_CONFIDENCE = 0.6
LOW_CONFIDENCE_TEXT = ("화면이 안내와 달라 보여요. 앱이 업데이트됐을 수 있어요. "
                       "은행 고객센터에 '안심차단 신청 메뉴'를 물어보시면 가장 빨라요.")

SYSTEM_PROMPT = """너는 은행 앱 화면을 보고, 주어진 신청 단계 목록 중 지금 화면이 몇 단계인지 고르는 판별기다.
각 단계의 key_texts(그 화면에만 보이는 글자)와 screen_hint를 근거로 판단한다.
JSON만 출력한다: {"step": 단계번호 또는 null, "confidence": 0~1 사이 숫자}
확실하지 않으면 step을 null로 둔다. 화면 속 이름, 계좌번호 같은 개인정보는 절대 출력하지 않는다."""


_STEP_IN_NAME = re.compile(r"step[_-]?(\d{1,2})", re.IGNORECASE)


@dataclass
class StepMatch:
    step_no: int | None
    confidence: float
    instruction: str


def demo_match_step(filename: str, guide: dict) -> StepMatch:
    """데모 모드: 파일 이름의 step3 같은 표시로 단계를 고른다. 안내 문장은 똑같이 가이드 데이터에서 가져온다."""
    steps = {s["no"]: s for s in guide["steps"]}
    m = _STEP_IN_NAME.search(filename or "")
    if not m or int(m.group(1)) not in steps:
        return StepMatch(None, 0.0, guide["steps"][0]["instruction"])
    no = int(m.group(1))
    return StepMatch(no, 1.0, steps[no]["instruction"])


def match_step(image: bytes, mime: str, guide: dict, llm) -> StepMatch:
    steps = {s["no"]: s for s in guide["steps"]}
    listing = json.dumps([{k: s[k] for k in ("no", "screen_hint", "key_texts")} for s in guide["steps"]],
                         ensure_ascii=False)
    result = llm.complete_json(SYSTEM_PROMPT, f"[신청 단계 목록]\n{listing}", image=(image, mime))
    if not isinstance(result, dict):
        return StepMatch(None, 0.0, LOW_CONFIDENCE_TEXT)
    step, conf = result.get("step"), result.get("confidence")
    if not isinstance(step, int) or isinstance(step, bool) or not isinstance(conf, (int, float)):
        return StepMatch(None, 0.0, LOW_CONFIDENCE_TEXT)
    if step not in steps or conf < MIN_CONFIDENCE:
        return StepMatch(None, float(conf), LOW_CONFIDENCE_TEXT)
    return StepMatch(step, float(conf), steps[step]["instruction"])
