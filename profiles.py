"""Local player profiles and resumable game state."""
import json
import uuid
from pathlib import Path


class ProfileStore:
    def __init__(self, path, legacy):
        self.path = Path(path)
        self.legacy = Path(legacy)
        self.data = {"active": None, "profiles": {}}
        if self.path.exists():
            self.data = json.loads(self.path.read_text(encoding="utf-8"))
        elif self.legacy.exists():
            scores = json.loads(self.legacy.read_text(encoding="utf-8"))
            self.create("原有玩家", scores)

    @property
    def active(self):
        return self.data["profiles"].get(self.data["active"])

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    def create(self, name, scores=None):
        name = name.strip()
        if not name or len(name) > 16:
            raise ValueError("请输入 1 至 16 个字符的名称")
        if any(p["name"].casefold() == name.casefold() for p in self.data["profiles"].values()):
            raise ValueError("该名称已存在")
        key = uuid.uuid4().hex
        self.data["profiles"][key] = {"name": name, "scores": scores or {}, "game": None}
        self.data["active"] = key
        self.save()
        return key

    def select(self, key):
        if key not in self.data["profiles"]:
            raise ValueError("档案不存在")
        self.data["active"] = key
        self.save()

    def delete(self, key):
        del self.data["profiles"][key]
        if self.data["active"] == key:
            self.data["active"] = next(iter(self.data["profiles"]), None)
        self.save()
