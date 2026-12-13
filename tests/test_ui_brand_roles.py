"""The VoiceRig UI draws with Kaliv's colour roles and with nothing else.

The role values are ModelRig's (assets/design/kaliv-ui-guide/kaliv-ui-tokens.json,
schema 2.0, dark theme). This file reads only the stylesheet and the page, so it
runs without the application's dependencies.
"""
from __future__ import annotations

import re
from pathlib import Path

UI_DIR = Path(__file__).resolve().parents[1] / "voicerig" / "ui"

KALIV_ROLES = {
    "--kaliv-canvas": "#0B0A09",
    "--kaliv-sheet": "#120E0A",
    "--kaliv-surface-dim": "#14110E",
    "--kaliv-surface": "#171411",
    "--kaliv-elevated": "#211B16",
    "--kaliv-border": "#2A2521",
    "--kaliv-user-bubble-border": "#2F2A24",
    "--kaliv-caps": "#857A6C",
    "--kaliv-muted": "#A89D90",
    "--kaliv-text-soft": "#E9DFCA",
    "--kaliv-text": "#F3EFE6",
    "--kaliv-accent": "#D4AB52",
    "--kaliv-gold-fill": "#B08A3E",
    "--kaliv-gold-on": "#2B1C05",
    "--kaliv-ok": "#77836D",
    "--kaliv-warn": "#A08050",
    "--kaliv-danger": "#C96B5D",
}
COLOUR = re.compile(r"#[0-9A-Fa-f]{3,8}\b|rgba?\([^)]*\)|hsla?\([^)]*\)")
SHADOW = re.compile(r"rgba\(0, 0, 0, \.\d+\)")


def _stylesheet() -> tuple[str, str]:
    """Return (the role block, everything after it), comments removed."""
    css = re.sub(r"/\*.*?\*/", "", (UI_DIR / "styles.css").read_text(encoding="utf-8"), flags=re.DOTALL)
    match = re.match(r"\s*:root\s*\{([^}]*)\}", css)
    assert match, "styles.css starts with the role block"
    return match.group(1), css[match.end():]


def test_the_role_block_carries_the_kaliv_values() -> None:
    roles, _ = _stylesheet()
    declared = dict(re.findall(r"(--kaliv-[a-z-]+):\s*(#[0-9A-Fa-f]{6});", roles))
    assert declared == KALIV_ROLES


def test_no_rule_names_a_colour_of_its_own() -> None:
    _, rules = _stylesheet()
    literals = [m.group(0) for m in COLOUR.finditer(rules) if not SHADOW.fullmatch(m.group(0))]
    assert literals == []


def test_every_role_used_is_declared() -> None:
    roles, rules = _stylesheet()
    declared = set(re.findall(r"(--kaliv-[a-z-]+)\s*:", roles))
    used = set(re.findall(r"var\((--kaliv-[a-z-]+)\)", rules))
    assert used <= declared
    assert set(KALIV_ROLES) <= used, "a declared colour role nothing uses is a leftover"


def test_the_primary_action_is_the_kaliv_gold_button() -> None:
    _, rules = _stylesheet()
    primary = re.search(r"\.primary\s*\{([^}]*)\}", rules)
    assert primary
    assert "background: var(--kaliv-gold-fill)" in primary.group(1)
    assert "color: var(--kaliv-gold-on)" in primary.group(1)


def test_the_three_statuses_keep_three_roles() -> None:
    _, rules = _stylesheet()
    for state, role in (("good", "ok"), ("warn", "warn"), ("bad", "danger")):
        rule = re.search(rf"\.status\.{state}\s*\{{([^}}]*)\}}", rules)
        assert rule, state
        assert f"border-color: var(--kaliv-{role})" in rule.group(1)
        assert f"inset 3px 0 0 var(--kaliv-{role})" in rule.group(1)


def test_the_page_names_the_family() -> None:
    html = (UI_DIR / "index.html").read_text(encoding="utf-8")
    assert '<div class="eyebrow">Kaliv · ModelRig Voice</div>' in html
    assert html.index('class="eyebrow"') < html.index("<h1>VoiceRig</h1>")
