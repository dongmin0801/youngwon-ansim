import pytest

from app.db import Store


@pytest.fixture
def store(tmp_path):
    return Store(str(tmp_path / "t.db"))


def test_created_session_exists(store):
    sid = store.create_session()
    assert store.session_exists(sid)
    assert not store.session_exists("nope")


def test_progress_keeps_latest_status(store):
    sid = store.create_session()
    store.set_progress(sid, "loan_block", "started")
    store.set_progress(sid, "loan_block", "done")
    assert store.get_progress(sid) == {"loan_block": "done"}


def test_invalid_status_rejected(store):
    sid = store.create_session()
    with pytest.raises(ValueError):
        store.set_progress(sid, "loan_block", "hacked")


def test_question_count_ignores_spacing_and_punctuation(store):
    sid = store.create_session()
    assert store.bump_question(sid, "이거 켜면 대출 못 받나요?") == 1
    assert store.bump_question(sid, "이거켜면 대출못받나요") == 2


def test_save_choice_roundtrip(store):
    sid = store.create_session()
    store.save_choice(sid, ["identity"], "KB국민은행")
    assert store.get_choice(sid) == (["identity"], "KB국민은행")
