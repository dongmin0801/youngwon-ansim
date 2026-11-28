"""사용자에게 나가는 모든 생성 문장이 거치는 안전 필터.

위험한 요구(송금, 인증번호·비밀번호·계좌번호를 넘기라는 말, 안전계좌)가 한 문장이라도 있으면
답변 전체를 고정 문구로 바꾼다. 부정 표현은 요구 동사 바로 뒤에 붙은 경우("알려주지 마세요")만 인정한다.
"""
import re
from urllib.parse import urlparse

SAFE_REPLACEMENT = (
    "이 답변은 안전을 위해 표시하지 않았어요. "
    "안심길잡이는 송금, 인증번호, 비밀번호, 계좌번호를 절대 요구하지 않아요."
)

# 숫자 앞뒤에 한글이 붙어도 잡히도록 \b 대신 숫자 경계를 쓴다.
_RESIDENT = re.compile(r"(?<!\d)\d{6}-?[1-4]\d{6}(?!\d)")
_CARD = re.compile(r"(?<!\d)\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}(?!\d)")
# 마지막 묶음이 5자리 이상일 때만 계좌번호로 본다 (02-2100-2974 같은 전화번호는 남긴다).
_ACCOUNT = re.compile(r"(?<!\d)\d{2,6}-\d{2,6}-\d{5,8}(?!\d)")

_SCHEME_URL = re.compile(r"https?://[^\s)\]>\"']+")
_BARE_URL = re.compile(
    r"(?<![\w@/.])(?:www\.)?[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|net|org|kr|ly|io|co|me|xyz|site|info|biz|link|app)"
    r"(?:/[^\s)\]>\"']*)?", re.IGNORECASE)
_ABSOLUTE = re.compile(r"(100\s*%|완벽하게|절대로?)\s*안전(해요|합니다|하다|함)?")

_SECRET = r"(인증번호|비밀번호|OTP|보안카드|인증서|계좌번호|카드번호|주민번호)"
_GIVE = re.compile(_SECRET + r"[^.!?\n]{0,12}?(알려|불러|보내|말해|전달해)")
_ENTER = re.compile(_SECRET + r"[^.!?\n]{0,12}?입력")
# 입력 요구는 '우리 쪽/제3자'에게 넣으라는 문맥일 때만 위험하다.
_ENTER_TARGETS = ("여기", "이곳", "채팅", "저에게", "저한테", "링크", "문자", "상담원", "직원", "아래", "이 앱")
_NEGATED_AFTER = re.compile(r"^\s?(주|드리)?(시|지)?\s?지?\s?(마|말|않)")
_TRANSFER = [
    re.compile(r"(송금|이체|입금)(해|하여|하셔|하)\s?(주세요|주시|줘|세요|야)"),
    re.compile(r"돈을?\s?(보내|옮겨)\s?(주세요|줘|주시|야|라)"),
]
_ALWAYS = re.compile(r"안전\s?계좌")
_SENTENCE = re.compile(r"[^.!?\n]+[.!?]?")


def _give_is_dangerous(sentence: str) -> bool:
    for m in _GIVE.finditer(sentence):
        if not _NEGATED_AFTER.match(sentence[m.end():]):
            return True
    return False


def _sentence_is_dangerous(s: str) -> bool:
    if _ALWAYS.search(s) or any(p.search(s) for p in _TRANSFER):
        return True
    if _give_is_dangerous(s):
        return True
    return bool(_ENTER.search(s)) and any(t in s for t in _ENTER_TARGETS)


def _host_allowed(host: str, whitelist: list[str]) -> bool:
    host = host.lower()
    return any(host == d or host.endswith("." + d) for d in whitelist)


def _filter_url(match: re.Match, whitelist: list[str], bare: bool) -> str:
    raw = match.group(0)
    host = urlparse(("http://" + raw) if bare else raw).hostname or ""
    return raw if _host_allowed(host, whitelist) else "[링크 제거됨]"


def sanitize(text: str, whitelist: list[str]) -> str:
    if not text:
        return text
    if any(_sentence_is_dangerous(s) for s in _SENTENCE.findall(text)):
        return SAFE_REPLACEMENT
    text = _RESIDENT.sub("[가림]", text)
    text = _CARD.sub("[가림]", text)
    text = _ACCOUNT.sub("[가림]", text)
    # 스킴 있는 링크를 먼저 처리하고, 남은 글자에서 스킴 없는 도메인을 찾는다.
    parts = _SCHEME_URL.split(text)
    links = [_filter_url(m, whitelist, bare=False) for m in _SCHEME_URL.finditer(text)]
    parts = [_BARE_URL.sub(lambda m: _filter_url(m, whitelist, bare=True), p) for p in parts]
    text = "".join(p + (links[i] if i < len(links) else "") for i, p in enumerate(parts))
    text = _ABSOLUTE.sub("대표 유형에 대비했어요", text)
    return text
