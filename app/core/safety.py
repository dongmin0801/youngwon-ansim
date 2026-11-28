"""사용자에게 나가는 모든 문장이 거치는 안전 필터."""
import re
from urllib.parse import urlparse

SAFE_REPLACEMENT = (
    "이 답변은 안전을 위해 표시하지 않았어요. "
    "안심길잡이는 송금, 인증번호, 비밀번호, 계좌번호를 절대 요구하지 않아요."
)

_RESIDENT = re.compile(r"\b\d{6}-?[1-4]\d{6}\b")
_CARD = re.compile(r"\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b")
# 마지막 묶음이 5자리 이상일 때만 계좌번호로 본다 (02-2100-2974 같은 전화번호는 남긴다).
_ACCOUNT = re.compile(r"\b\d{2,6}-\d{2,6}-\d{5,8}\b")
_URL = re.compile(r"https?://[^\s)\]>\"']+")
_ABSOLUTE = re.compile(r"(100\s*%|완벽하게|절대로?)\s*안전(해요|합니다|하다|함)?")

_DANGER = [
    re.compile(r"(인증번호|비밀번호|OTP|보안카드|공인인증서|인증서)[^.!?\n]{0,12}(알려|입력해\s?주|불러\s?주|보내\s?주|말해\s?주)"),
    re.compile(r"(송금|이체|입금)(해|하여|하셔)\s?(주세요|주시|줘|야\s?합니다)"),
    re.compile(r"안전\s?계좌"),
]
_NEGATION = ("않", "말아", "마세요", "금지", "절대", "없어요")
_SENTENCE = re.compile(r"[^.!?\n]+[.!?]?")


def _is_dangerous(text: str) -> bool:
    for sentence in _SENTENCE.findall(text):
        if any(p.search(sentence) for p in _DANGER) and not any(n in sentence for n in _NEGATION):
            return True
    return False


def _url_allowed(url: str, whitelist: list[str]) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in whitelist)


def sanitize(text: str, whitelist: list[str]) -> str:
    if not text:
        return text
    if _is_dangerous(text):
        return SAFE_REPLACEMENT
    text = _RESIDENT.sub("[가림]", text)
    text = _CARD.sub("[가림]", text)
    text = _ACCOUNT.sub("[가림]", text)
    text = _URL.sub(lambda m: m.group(0) if _url_allowed(m.group(0), whitelist) else "[링크 제거됨]", text)
    text = _ABSOLUTE.sub("대표 유형에 대비했어요", text)
    return text
