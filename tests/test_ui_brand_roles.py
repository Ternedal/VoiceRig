"""The VoiceRig UI draws with Kaliv's colour roles and with nothing else.

The role values are ModelRig's (assets/design/kaliv-ui-guide/kaliv-ui-tokens.json,
schema 2.0, dark theme). This file reads only the stylesheet, the page and the
scripts as text, so it runs without the application's dependencies.

It reads every place CSS can come from in voicerig/ui: the stylesheet, <style>
elements, style="" attributes in the page and in markup that JavaScript
builds, and SVG presentation attributes.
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
# Type roles declared next to the colours. Not colours, but the same rule
# applies to them: declared once, in the role block.
KALIV_TYPE_ROLES = {
    "--kaliv-type-body-family",
    "--kaliv-type-caps-label-size",
    "--kaliv-type-caps-label-weight",
    "--kaliv-type-caps-label-tracking",
}
SHADOW = "000000"

# --- CSS reading for the colour contract -------------------------------------
# The same helpers are used, word for word, by BodyRig's and VoiceRig's UI
# contract tests. They read CSS the way a browser would for this purpose:
# comments are dropped, at-rules that group rules are entered, and a rule is a
# selector with a list of declarations.

CSS_NAMED_COLOURS = frozenset("""
aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue blueviolet brown
burlywood cadetblue chartreuse chocolate coral cornflowerblue cornsilk crimson cyan darkblue darkcyan
darkgoldenrod darkgray darkgreen darkgrey darkkhaki darkmagenta darkolivegreen darkorange darkorchid
darkred darksalmon darkseagreen darkslateblue darkslategray darkslategrey darkturquoise darkviolet
deeppink deepskyblue dimgray dimgrey dodgerblue firebrick floralwhite forestgreen fuchsia gainsboro
ghostwhite gold goldenrod gray green greenyellow grey honeydew hotpink indianred indigo ivory khaki
lavender lavenderblush lawngreen lemonchiffon lightblue lightcoral lightcyan lightgoldenrodyellow
lightgray lightgreen lightgrey lightpink lightsalmon lightseagreen lightskyblue lightslategray
lightslategrey lightsteelblue lightyellow lime limegreen linen magenta maroon mediumaquamarine
mediumblue mediumorchid mediumpurple mediumseagreen mediumslateblue mediumspringgreen mediumturquoise
mediumvioletred midnightblue mintcream mistyrose moccasin navajowhite navy oldlace olive olivedrab
orange orangered orchid palegoldenrod palegreen paleturquoise palevioletred papayawhip peachpuff peru
pink plum powderblue purple rebeccapurple red rosybrown royalblue saddlebrown salmon sandybrown
seagreen seashell sienna silver skyblue slateblue slategray slategrey snow springgreen steelblue tan
teal thistle tomato turquoise violet wheat white whitesmoke yellow yellowgreen
""".split())
# System colours and the other ways CSS can name a colour without a literal.
CSS_SYSTEM_COLOURS = frozenset("""
accentcolor accentcolortext activetext buttonborder buttonface buttontext canvas canvastext field
fieldtext graytext highlight highlighttext linktext mark marktext selecteditem selecteditemtext
visitedtext
""".split())
COLOUR_FUNCTIONS_REFUSED = frozenset(
    "hsl hsla hwb lab lch oklab oklch color color-mix device-cmyk light-dark contrast-color".split()
)


def css_without_comments(css: str) -> str:
    return re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)


def css_declarations(body: str) -> list[tuple[str, str]]:
    """`a: b; c: d` as [(a, b), (c, d)], splitting only on top-level semicolons."""
    parts: list[str] = []
    depth = 0
    quote = ""
    current = ""
    for char in body:
        if quote:
            current += char
            if char == quote:
                quote = ""
            continue
        if char in "\"'":
            quote = char
        elif char == "(":
            depth += 1
        elif char == ")":
            depth = max(0, depth - 1)
        elif char == ";" and depth == 0:
            parts.append(current)
            current = ""
            continue
        current += char
    parts.append(current)
    found = []
    for part in parts:
        name, colon, value = part.partition(":")
        if colon and name.strip():
            found.append((name.strip().lower() if not name.strip().startswith("--") else name.strip(), " ".join(value.split())))
    return found


def css_rules(css: str) -> list[tuple[str, list[tuple[str, str]]]]:
    """Every rule in source order as (selector, declarations); grouping at-rules are entered."""
    css = css_without_comments(css)
    rules: list[tuple[str, list[tuple[str, str]]]] = []

    def walk(text: str) -> None:
        position = 0
        while True:
            open_at = text.find("{", position)
            if open_at == -1:
                return
            depth = 1
            cursor = open_at + 1
            while cursor < len(text) and depth:
                depth += {"{": 1, "}": -1}.get(text[cursor], 0)
                cursor += 1
            prelude = " ".join(text[position:open_at].split())
            body = text[open_at + 1:cursor - 1]
            if "{" in body:
                walk(body)
            else:
                rules.append((prelude, css_declarations(body)))
            position = cursor

    walk(css)
    return rules


def colours_in(value: str) -> tuple[list[str], list[str]]:
    """(RRGGBB of every colour literal in a CSS value, everything that names a colour another way)."""
    value = re.sub(r"url\([^)]*\)", " ", value)
    value = re.sub(r"\"[^\"]*\"|'[^']*'", " ", value)
    value = re.sub(r"var\(\s*--[A-Za-z0-9_-]+\s*", "var(", value)
    literals: list[str] = []
    refused: list[str] = []
    for match in re.finditer(r"#([0-9A-Fa-f]+)\b", value):
        digits = match.group(1)
        if len(digits) in (3, 4):
            literals.append("".join(char * 2 for char in digits[:3]).upper())
        elif len(digits) in (6, 8):
            literals.append(digits[:6].upper())
        else:
            refused.append(match.group(0))
    for match in re.finditer(r"(?<![\w-])([A-Za-z][A-Za-z0-9-]*)\(", value):
        name = match.group(1).lower()
        if name not in ("rgb", "rgba") and name not in COLOUR_FUNCTIONS_REFUSED:
            continue
        depth = 1
        cursor = match.end()
        while cursor < len(value) and depth:
            depth += {"(": 1, ")": -1}.get(value[cursor], 0)
            cursor += 1
        call = value[match.start():cursor]
        channels = re.fullmatch(
            r"rgba?\(\s*(\d{1,3})\s*[, ]\s*(\d{1,3})\s*[, ]\s*(\d{1,3})\s*(?:[,/]\s*[\d.]+%?\s*)?\)", call, flags=re.IGNORECASE
        )
        if name in ("rgb", "rgba") and channels and all(int(part) <= 255 for part in channels.groups()):
            literals.append("%02X%02X%02X" % tuple(int(part) for part in channels.groups()))
        else:
            refused.append(call)
    words = re.sub(r"[A-Za-z][A-Za-z0-9-]*\(", " (", value)
    for word in re.findall(r"(?<![\w#.-])[A-Za-z][A-Za-z-]*(?![\w(-])", words):
        if word.lower() in CSS_NAMED_COLOURS or word.lower() in CSS_SYSTEM_COLOURS:
            refused.append(word)
    return literals, refused
# --- end of the shared helpers ------------------------------------------------


def _css_sources() -> list[tuple[str, list[tuple[str, list[tuple[str, str]]]]]]:
    """Every place CSS can come from in voicerig/ui, as (where, rules)."""
    sources = []
    for path in sorted(UI_DIR.iterdir()):
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".css":
            sources.append((path.name, css_rules(text)))
        if path.suffix in {".html", ".js"}:
            for block in re.findall(r"<style[^>]*>(.*?)</style>", text, flags=re.DOTALL | re.IGNORECASE):
                sources.append((f"{path.name} <style>", css_rules(block)))
            inline = [
                ("style attribute", css_declarations(match.group(2)))
                for match in re.finditer(r"""style\s*=\s*(["'])(.*?)\1""", text, flags=re.DOTALL)
            ]
            inline += [
                (f"{match.group(1)} attribute", [(match.group(1), match.group(3))])
                for match in re.finditer(
                    r"""(?<![\w-])(fill|stroke|stop-color|flood-color|lighting-color|color|bgcolor)\s*=\s*(["'])(.*?)\2""", text
                )
            ]
            if inline:
                sources.append((f"{path.name} attributes", inline))
    return sources


def _stylesheet() -> list[tuple[str, list[tuple[str, str]]]]:
    return css_rules((UI_DIR / "styles.css").read_text(encoding="utf-8"))


def _rule(selector: str) -> dict[str, str]:
    found = [declarations for name, declarations in _stylesheet() if name == selector]
    assert len(found) == 1, f"{selector} is one rule"
    return dict(found[0])


def test_every_role_is_declared_once_in_the_role_block_with_the_kaliv_value() -> None:
    """A role declared a second time wins the cascade, wherever it is declared.

    `:root { --kaliv-ok: var(--kaliv-danger); }` at the end of the stylesheet
    names no colour at all, and makes success look like failure.
    """
    first_selector, first_declarations = _stylesheet()[0]
    assert first_selector == ":root"
    assert {name for name, _ in first_declarations} == set(KALIV_ROLES) | KALIV_TYPE_ROLES

    declared = [
        (where, index, selector, name, value)
        for where, rules in _css_sources()
        for index, (selector, declarations) in enumerate(rules)
        for name, value in declarations
        if name.startswith("--")
    ]
    assert sorted(name for *_, name, _ in declared) == sorted(set(KALIV_ROLES) | KALIV_TYPE_ROLES), (
        "every custom property is a role, and each is declared exactly once"
    )
    for where, index, selector, name, value in declared:
        assert (where, index, selector) == ("styles.css", 0, ":root"), f"{name} is declared in {where}, rule {index}, {selector}"
        if name in KALIV_ROLES:
            assert value.upper() == KALIV_ROLES[name], f"{name} is {value}"


def test_no_rule_names_a_colour_of_its_own() -> None:
    """Below the role block a colour is a role, or the black of a shadow.

    Hex and rgb()/rgba() are read as values. Every other way of naming a colour
    is refused: a colour keyword, hsl(), oklch(), color(), color-mix() and the
    rest cannot be held to a list of values.
    """
    own: list[str] = []
    refused: list[str] = []
    for where, rules in _css_sources():
        for index, (selector, declarations) in enumerate(rules):
            in_role_block = (where, index) == ("styles.css", 0)
            for name, value in declarations:
                literals, other = colours_in(value)
                refused += [f"{where}: {selector} {{ {name}: {item} }}" for item in other]
                if in_role_block and name in KALIV_ROLES:
                    continue
                own += [f"{where}: {selector} {{ {name}: #{literal} }}" for literal in literals if literal != SHADOW]
                if literals and name != "box-shadow":
                    own.append(f"{where}: {selector} {{ {name} }} uses black outside a shadow")
    assert own == []
    assert refused == []


def test_every_role_used_is_declared_and_every_colour_role_is_used() -> None:
    used = {
        name
        for where, rules in _css_sources()
        for _, declarations in rules
        for _, value in declarations
        for name in re.findall(r"var\(\s*(--[A-Za-z0-9_-]+)", value)
    }
    assert used <= set(KALIV_ROLES) | KALIV_TYPE_ROLES
    assert set(KALIV_ROLES) <= used, "a declared colour role nothing uses is a leftover"


def test_javascript_sets_neither_a_role_nor_a_colour() -> None:
    """Scripts move and size things; the colour of a state belongs to a class in the stylesheet."""
    sets_colour = re.compile(
        r"""\.style\.(color|background|backgroundColor|backgroundImage|border\w*Color|border|outline\w*|"""
        r"""boxShadow|textShadow|fill|stroke|caretColor|accentColor|cssText)\s*=|"""
        r"""setProperty\(|"""
        r"""setAttribute\(\s*["'`](style|fill|stroke|stop-color|color)["'`]"""
    )
    offenders = [
        f"{path.name}:{number}"
        for path in sorted(UI_DIR.glob("*.js"))
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if sets_colour.search(line) or re.search(r"(?<![\w-])--kaliv-[a-z-]+\s*[:,]", line)
    ]
    assert offenders == []


def test_the_primary_action_is_the_kaliv_gold_button() -> None:
    primary = _rule(".primary")
    assert primary["background"] == "var(--kaliv-gold-fill)"
    assert primary["color"] == "var(--kaliv-gold-on)"


def test_the_three_statuses_keep_three_roles() -> None:
    seen = set()
    for state, role in (("good", "ok"), ("warn", "warn"), ("bad", "danger")):
        rule = _rule(f".status.{state}")
        assert rule["border-color"] == f"var(--kaliv-{role})"
        assert rule["box-shadow"] == f"inset 3px 0 0 var(--kaliv-{role})"
        seen.add(rule["border-color"])
    assert len(seen) == 3
    assert len({KALIV_ROLES["--kaliv-ok"], KALIV_ROLES["--kaliv-warn"], KALIV_ROLES["--kaliv-danger"]}) == 3


def test_the_page_names_the_family() -> None:
    html = (UI_DIR / "index.html").read_text(encoding="utf-8")
    assert '<div class="eyebrow">Kaliv · ModelRig Voice</div>' in html
    assert html.index('class="eyebrow"') < html.index("<h1>VoiceRig</h1>")
