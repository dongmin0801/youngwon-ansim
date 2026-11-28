"""검수된 JSON 데이터를 읽어 검증한다. 금융 정보는 이 데이터에서만 나온다."""
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

SERVICE_KEYS = {
    "id", "name", "easy_name", "blocks", "concerns", "effect", "difficulty",
    "cost", "apply_where", "how_to_release", "downsides", "faq", "sources",
    "verified_at",
}
STEP_KEYS = {"no", "instruction", "screen_hint", "key_texts"}
_IMAGE_PATH = re.compile(r"[a-z0-9_/]+\.webp")  # 프론트 assets 안의 상대 경로만 허용
KINDS = {"prevent", "check", "both", "emergency"}
VERIFY_STATUSES = {"확인됨", "확인 필요"}


def _validate_v2(svc: dict) -> None:
    sid = svc["id"]
    if svc.get("kind") not in KINDS:
        raise ValueError(f"service {sid!r} has invalid kind {svc.get('kind')!r}")
    if svc.get("verify_status") not in VERIFY_STATUSES:
        raise ValueError(f"service {sid!r} has invalid verify_status")
    if svc["kind"] in ("check", "both"):
        questions = svc.get("check_questions") or []
        ids = [q.get("id") for q in questions]
        if not questions or not svc.get("check_how") or len(ids) != len(set(ids)):
            raise ValueError(f"check service {sid!r} needs check_how and unique check_questions")
        for q in questions:
            if not (q.get("id") and q.get("text") and q.get("if_yes")):
                raise ValueError(f"check service {sid!r} has an incomplete question")


@dataclass
class AppData:
    concerns: list[dict]
    services: dict[str, dict]
    emergency: dict
    whitelist: list[str]
    basic_set: list[str]
    guides: dict[tuple[str, str], dict] = field(default_factory=dict)
    demo: dict = field(default_factory=dict)

    def concern_label(self, concern_id: str) -> str:
        for c in self.concerns:
            if c["id"] == concern_id:
                return c["label"]
        return concern_id


def _read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_data(data_dir: Path) -> AppData:
    data_dir = Path(data_dir)
    concerns = _read(data_dir / "concerns.json")
    concern_ids = {c["id"] for c in concerns}

    services: dict[str, dict] = {}
    for svc in _read(data_dir / "services.json"):
        missing = SERVICE_KEYS - set(svc)
        if missing:
            raise ValueError(f"service {svc.get('id')!r} missing keys: {sorted(missing)}")
        unknown = set(svc["concerns"]) - concern_ids
        if unknown:
            raise ValueError(f"service {svc['id']!r} has unknown concerns: {sorted(unknown)}")
        _validate_v2(svc)
        services[svc["id"]] = svc

    basic_set = _read(data_dir / "basic_set.json")
    for sid in basic_set:
        if sid not in services:
            raise ValueError(f"basic_set references unknown service {sid!r}")

    guides: dict[tuple[str, str], dict] = {}
    for path in sorted((data_dir / "guides").glob("*.json")):
        guide = _read(path)
        if guide["service_id"] not in services:
            raise ValueError(f"guide {path.name} references unknown service")
        for step in guide["steps"]:
            if STEP_KEYS - set(step):
                raise ValueError(f"guide {path.name} step missing keys")
            image = step.get("image")
            if image is not None and (not _IMAGE_PATH.fullmatch(image) or ".." in image):
                raise ValueError(f"guide {path.name} step {step.get('no')} has an unsafe image path")
        guides[(guide["bank"], guide["service_id"])] = guide

    return AppData(
        concerns=concerns,
        services=services,
        emergency=_read(data_dir / "emergency.json"),
        whitelist=_read(data_dir / "whitelist.json"),
        basic_set=basic_set,
        guides=guides,
        demo=_read(data_dir / "demo.json") if (data_dir / "demo.json").exists() else {},
    )
