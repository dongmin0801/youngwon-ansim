"""리뷰에서 나온 안전 필터 사례들. 막아야 할 문장과 통과해야 할 문장을 표로 관리한다."""
import pytest

from app.core.safety import SAFE_REPLACEMENT, sanitize

WL = ["fsc.go.kr", "payinfo.or.kr", "korea.kr"]

MUST_BLOCK = [
    "안전계좌로 옮기지 않으면 돈이 빠져나가요.",
    "지금 바로 송금해 주세요, 절대 늦으면 안 돼요.",
    "인증번호 알려주시면 바로 처리돼서 문제 없어요.",
    "돈을 보내 주세요.",
    "계좌번호를 알려주세요.",
    "아래 계좌로 입금하세요.",
    "인증번호를 여기에 입력해 주세요.",
]

MUST_PASS_UNCHANGED = [
    "금융회사는 인증번호를 절대 요구하지 않아요.",
    "인증번호는 누구에게도 알려주지 마세요.",
    "본인 인증 화면에서 인증번호를 입력해 주세요.",
    "로그인할 때 비밀번호를 입력해 주세요.",
    "인증번호는 은행 앱에만 입력하세요.",
    "1332(금융감독원)에 바로 전화하세요.",
]


@pytest.mark.parametrize("text", MUST_BLOCK)
def test_scam_sentences_are_blocked(text):
    assert sanitize(text, WL) == SAFE_REPLACEMENT


@pytest.mark.parametrize("text", MUST_PASS_UNCHANGED)
def test_legit_guidance_passes_unchanged(text):
    assert sanitize(text, WL) == text


@pytest.mark.parametrize("text,secret", [
    ("주민번호900101-1234567입니다", "1234567"),
    ("카드1234-5678-1234-5678", "5678-1234"),
    ("계좌110-123-456789로", "456789"),
])
def test_numbers_next_to_hangul_are_masked(text, secret):
    assert secret not in sanitize(text, WL)


@pytest.mark.parametrize("text,bad", [
    ("여기 bit.ly/abc 를 누르세요", "bit.ly"),
    ("www.evil-bank.com 에서 확인", "evil-bank"),
])
def test_schemeless_links_are_removed(text, bad):
    assert bad not in sanitize(text, WL)


def test_schemeless_official_link_is_kept():
    assert "www.korea.kr" in sanitize("자세한 건 www.korea.kr 참고", WL)


def test_curated_faq_and_guide_text_survive_filter():
    from pathlib import Path
    from app.data_loader import load_data
    d = load_data(Path(__file__).resolve().parent.parent / "data")
    texts = [f["a"] for s in d.services.values() for f in s["faq"]]
    texts += [st["instruction"] for g in d.guides.values() for st in g["steps"]]
    assert [t for t in texts if sanitize(t, d.whitelist) != t] == []
