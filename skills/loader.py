from dataclasses import dataclass
from pathlib import Path

import yaml

from conf.config import Settings


@dataclass
class Skill:
    name: str
    description: str
    triggers: list[str]
    content: str


class SkillLoader:
    def __init__(self, settings: Settings):
        self.skills_dir = Path(settings.skills_dir)
        self._skills: list[Skill] = []
        self._load()

    def _load(self) -> None:
        if not self.skills_dir.exists():
            return
        for skill_file in self.skills_dir.rglob("SKILL.md"):
            skill = self._parse_skill(skill_file)
            if skill:
                self._skills.append(skill)

    def _parse_skill(self, path: Path) -> Skill | None:
        text = path.read_text(encoding="utf-8")
        if not text.startswith("---"):
            return Skill(name=path.parent.name, description="", triggers=[], content=text)
        parts = text.split("---", 2)
        if len(parts) < 3:
            return None
        meta = yaml.safe_load(parts[1]) or {}
        return Skill(
            name=meta.get("name", path.parent.name),
            description=meta.get("description", ""),
            triggers=meta.get("triggers", []),
            content=parts[2].strip(),
        )

    def match(self, message: str, intent: str | None = None) -> list[Skill]:
        matched = []
        lower = message.lower()
        for skill in self._skills:
            if intent == "skill_invoke" and skill.description:
                matched.append(skill)
                continue
            for trigger in skill.triggers:
                if trigger.lower() in lower:
                    matched.append(skill)
                    break
        return matched

    def format_skills(self, skills: list[Skill]) -> str:
        if not skills:
            return ""
        parts = ["## Active Skills"]
        for skill in skills:
            parts.append(f"### {skill.name}\n{skill.content}")
        return "\n\n".join(parts)
