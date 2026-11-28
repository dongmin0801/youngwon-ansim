from app.core.safety import SAFE_REPLACEMENT, sanitize

WL = ["fsc.go.kr", "payinfo.or.kr"]


def test_masks_resident_number():
    out = sanitize("주민번호 900101-1234567 입니다", WL)
    assert "1234567" not in out


def test_masks_card_number():
    assert "9012" not in sanitize("카드 1234-5678-9012-3456", WL)


def test_masks_account_number():
    assert "456789" not in sanitize("계좌 110-123-456789 로", WL)


def test_blocks_request_for_verification_code():
    assert sanitize("인증번호를 알려주시면 처리해 드릴게요", WL) == SAFE_REPLACEMENT


def test_blocks_request_to_transfer_money():
    assert sanitize("안전계좌로 송금해 주세요", WL) == SAFE_REPLACEMENT


def test_explaining_that_codes_are_never_requested_is_allowed():
    text = "금융회사는 인증번호를 절대 요구하지 않아요."
    assert sanitize(text, WL) == text


def test_removes_non_whitelisted_url_keeps_official():
    out = sanitize("여기 https://evil.com/x 와 https://www.fsc.go.kr/a 참고", WL)
    assert "evil.com" not in out
    assert "https://www.fsc.go.kr/a" in out


def test_lookalike_domain_is_removed():
    assert "fsc.go.kr.evil.com" not in sanitize("https://fsc.go.kr.evil.com/a", WL)


def test_replaces_absolute_safety_claims():
    out = sanitize("이제 100% 안전해요", WL)
    assert "100%" not in out
    assert "대표 유형에 대비" in out
