from pathlib import Path

from app.core.classifier import classify, is_emergency_by_rule
from app.data_loader import load_data

DATA = load_data(Path(__file__).resolve().parent.parent / "data")
TRIGGERS = DATA.emergency["triggers"]


class FakeLLM:
    def __init__(self, result):
        self.result = result
        self.calls = 0

    @property
    def enabled(self):
        return True

    def complete_json(self, system, user, image=None):
        self.calls += 1
        return self.result


def test_sent_money_is_emergency():
    assert is_emergency_by_rule("방금 돈 보냈어요", TRIGGERS)


def test_clicked_link_is_emergency_regardless_of_spacing():
    assert is_emergency_by_rule("택배 문자 링크 눌렀어요", TRIGGERS)
    assert is_emergency_by_rule("택배문자링크눌렀어요", TRIGGERS)


def test_worry_without_incident_is_not_emergency():
    assert not is_emergency_by_rule("개인정보 유출 뉴스가 무서워요", TRIGGERS)


def test_keyword_fallback_without_llm():
    result = classify("개인정보 유출 뉴스가 무서워요", DATA, None)
    assert "leaked" in result.concern_ids
    assert result.is_emergency is False


def test_llm_result_is_filtered_to_known_ids():
    result = classify("이상한 문자가 와요", DATA, FakeLLM({"concern_ids": ["sms", "bogus"], "is_emergency": False}))
    assert result.concern_ids == ["sms"]


def test_rule_overrides_llm_saying_not_emergency():
    result = classify("검찰이라며 돈 보냈어요", DATA, FakeLLM({"concern_ids": [], "is_emergency": False}))
    assert result.is_emergency is True


def test_broken_llm_output_falls_back_to_keywords():
    result = classify("대출이 몰래 생길까 봐요", DATA, FakeLLM(None))
    assert "identity" in result.concern_ids
