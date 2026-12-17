from __future__ import annotations
from pathlib import Path
from fastmcp import FastMCP

skills_mcp = FastMCP("Skills")
_SKILLS_DIR = Path(__file__).parent / "skills"

try:
    from fastmcp.server.providers.skills import SkillsDirectoryProvider  # type: ignore
    if _SKILLS_DIR.exists():
        skills_mcp.add_provider(SkillsDirectoryProvider(_SKILLS_DIR))
except Exception:
    pass


@skills_mcp.tool
async def list_skills() -> list[dict]:
    """List skill directories that contain a SKILL.md."""
    if not _SKILLS_DIR.exists():
        return []
    return [
        {"name": p.name, "path": str(p / "SKILL.md")}
        for p in sorted(_SKILLS_DIR.iterdir())
        if p.is_dir() and (p / "SKILL.md").exists()
    ]


@skills_mcp.tool
async def read_skill(skill_name: str) -> dict:
    """Return the SKILL.md content for a skill."""
    p = _SKILLS_DIR / skill_name / "SKILL.md"
    if not p.exists():
        return {"error": f"Skill {skill_name!r} not found"}
    return {"name": skill_name, "content": p.read_text(encoding="utf-8")}