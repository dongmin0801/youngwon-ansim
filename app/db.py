"""익명 세션과 진행 상태만 저장한다. 채팅 원문과 스크린샷은 저장하지 않는다."""
import hashlib
import json
import re
import sqlite3
import threading
import uuid
from datetime import datetime, timezone

STATUSES = {"recommended", "started", "done", "skipped"}
_STRIP = re.compile(r"[\s\W_]+")

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
  id TEXT PRIMARY KEY, concerns TEXT, bank TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS progress (
  session_id TEXT, service_id TEXT, status TEXT, updated_at TEXT,
  PRIMARY KEY (session_id, service_id));
CREATE TABLE IF NOT EXISTS checks (
  session_id TEXT, service_id TEXT, checked_at TEXT,
  PRIMARY KEY (session_id, service_id));
CREATE TABLE IF NOT EXISTS question_counts (
  session_id TEXT, topic_hash TEXT, count INTEGER,
  PRIMARY KEY (session_id, topic_hash));
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Store:
    def __init__(self, path: str):
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._lock = threading.Lock()
        with self._lock:
            self._conn.executescript(SCHEMA)

    def _exec(self, sql: str, args: tuple = ()):
        with self._lock:
            cur = self._conn.execute(sql, args)
            self._conn.commit()
            return cur.fetchall()

    def create_session(self) -> str:
        sid = str(uuid.uuid4())
        self._exec("INSERT INTO sessions (id, concerns, bank, created_at) VALUES (?, '[]', NULL, ?)", (sid, _now()))
        return sid

    def session_exists(self, sid: str) -> bool:
        return bool(self._exec("SELECT 1 FROM sessions WHERE id = ?", (sid,)))

    def save_choice(self, sid: str, concern_ids: list[str], bank: str | None) -> None:
        self._exec("UPDATE sessions SET concerns = ?, bank = ? WHERE id = ?",
                   (json.dumps(concern_ids, ensure_ascii=False), bank, sid))

    def get_choice(self, sid: str) -> tuple[list[str], str | None]:
        rows = self._exec("SELECT concerns, bank FROM sessions WHERE id = ?", (sid,))
        return (json.loads(rows[0][0]), rows[0][1]) if rows else ([], None)

    def set_progress(self, sid: str, service_id: str, status: str) -> None:
        if status not in STATUSES:
            raise ValueError(f"invalid status {status!r}")
        self._exec(
            "INSERT INTO progress (session_id, service_id, status, updated_at) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(session_id, service_id) DO UPDATE SET status = excluded.status, updated_at = excluded.updated_at",
            (sid, service_id, status, _now()))

    def get_progress(self, sid: str) -> dict[str, str]:
        return dict(self._exec("SELECT service_id, status FROM progress WHERE session_id = ?", (sid,)))

    def mark_checked(self, sid: str, service_id: str) -> None:
        # 점검 기록은 진행 상태와 따로 둔다. 점검이 "켜 둔 보호 장치" 상태를 덮어쓰지 않게 하기 위해서다.
        self._exec("INSERT INTO checks (session_id, service_id, checked_at) VALUES (?, ?, ?) "
                   "ON CONFLICT(session_id, service_id) DO UPDATE SET checked_at = excluded.checked_at",
                   (sid, service_id, _now()))

    def get_checked(self, sid: str) -> list[str]:
        return [r[0] for r in self._exec(
            "SELECT service_id FROM checks WHERE session_id = ? ORDER BY service_id", (sid,))]

    def bump_question(self, sid: str, question: str) -> int:
        key = hashlib.sha1(_STRIP.sub("", question.lower()).encode()).hexdigest()
        self._exec(
            "INSERT INTO question_counts (session_id, topic_hash, count) VALUES (?, ?, 1) "
            "ON CONFLICT(session_id, topic_hash) DO UPDATE SET count = count + 1", (sid, key))
        return self._exec("SELECT count FROM question_counts WHERE session_id = ? AND topic_hash = ?", (sid, key))[0][0]
