"""The agent skills shipped in src/appgraph/skills: front matter, command names that exist, nothing tied to this repo."""
from __future__ import annotations

import re
from pathlib import Path

import click
import pytest

from appgraph.cli import main

SKILLS_DIR = Path(__file__).resolve().parent.parent / "src" / "appgraph" / "skills"
EXPECTED = ("appgraph-blueprint", "appgraph-change", "appgraph-extract", "appgraph-build")

_FENCE = re.compile(r"^```[^\n]*\n(.*?)^```", re.S | re.M)
_INLINE = re.compile(r"`([^`\n]+)`")
_CMD = re.compile(r"(?:^|[\s(;&|])(?:appgraph|agr)\s+(\S.*)")


def code_chunks(text: str) -> list[str]:
    fenced = _FENCE.findall(text)
    return fenced + _INLINE.findall(_FENCE.sub("", text))


def named_commands(text: str) -> list[list[str]]:
    """The words after `appgraph`/`agr` in every code block or span of a skill, e.g. ['change', 'tasks', '--change', 'X']."""
    found = []
    for chunk in code_chunks(text):
        for line in chunk.splitlines():
            for m in _CMD.finditer(line):
                found.append(m.group(1).split())
    return found


def unknown_command(words: list[str]) -> str | None:
    """None when the leading words resolve in the click tree; else the command path that does not."""
    cmd: click.Command = main
    path = ["appgraph"]
    for w in words:
        if not isinstance(cmd, click.Group):
            return None
        if w.startswith(("-", "<", "[", "$", "\"", "'", "{", "...")) or not re.fullmatch(r"[a-z][a-z0-9-]*", w):
            return None
        nxt = cmd.commands.get(w)
        if nxt is None:
            return " ".join(path + [w])
        cmd, path = nxt, path + [w]
    return None


def front_matter(text: str) -> dict[str, str]:
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    assert m, "no front matter"
    out = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def skill_files() -> list[Path]:
    return sorted(SKILLS_DIR.glob("*/SKILL.md"))


# --- the checker itself ---------------------------------------------------------

def test_checker_accepts_real_commands_and_aliases():
    text = "Run `appgraph change tasks --change X`, then\n```bash\nagr blueprint validate f.graph.yaml\nappgraph validate f.graph.yaml\nagr openspec new change foo\n```\n"
    cmds = named_commands(text)
    assert len(cmds) == 4
    assert all(unknown_command(w) is None for w in cmds)


def test_checker_flags_a_misspelled_command():
    assert unknown_command(named_commands("Run `appgraph change taskz --change X`")[0]) == "appgraph change taskz"
    assert unknown_command(named_commands("```\nappgraph tools nope\n```")[0]) == "appgraph tools nope"
    assert unknown_command(named_commands("`appgraph frobnicate`")[0]) == "appgraph frobnicate"


def test_checker_ignores_prose_and_paths():
    assert named_commands("appgraph is a CLI; see src/appgraph/cli.py and `pip install app-graph`") == []


# --- the shipped skills ----------------------------------------------------------

def test_expected_skills_are_shipped():
    assert {p.parent.name for p in skill_files()} >= set(EXPECTED)


@pytest.mark.parametrize("path", skill_files(), ids=lambda p: p.parent.name)
def test_skill_front_matter(path):
    fm = front_matter(path.read_text())
    assert fm.get("name") == path.parent.name
    assert len(fm.get("description", "")) > 30


@pytest.mark.parametrize("path", skill_files(), ids=lambda p: p.parent.name)
def test_skill_names_only_existing_commands(path):
    bad = [(path.parent.name, c) for w in named_commands(path.read_text()) if (c := unknown_command(w))]
    assert not bad, f"skill names commands the CLI does not have: {bad}"


@pytest.mark.parametrize("path", skill_files(), ids=lambda p: p.parent.name)
def test_skill_is_portable(path):
    text = path.read_text()
    assert "~/app-graph" not in text and "/projects/digital-duck" not in text
    assert "src/appgraph" not in text
    assert re.search(r"(no arguments|empty arguments|without arguments)", text, re.I), "say what the skill does with no arguments"
