"""The VoiceRig UI draws with Kaliv's colour roles and with nothing else.

The role values are ModelRig's (assets/design/kaliv-ui-guide/kaliv-ui-tokens.json,
schema 2.0, dark theme). This file reads only the stylesheet, the page and the
scripts as text, so it runs without the application's dependencies.

It reads every place CSS can come from in voicerig/ui: the stylesheet, <style>
elements, style="" attributes in the page and in markup that JavaScript
builds, SVG presentation attributes, and any <style> element a script creates.
Scripts are held to a closed list of what they may do to presentation.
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
# --- markup reading -------------------------------------------------------------
# Pages, and markup that scripts build, are read as text. The patterns follow
# how a browser reads the same text: an end tag may carry whitespace and more
# before its ">", an element left open runs to the end of the text, and an
# attribute value may be quoted either way or not at all.

COLOUR_ATTRIBUTES = ("fill", "stroke", "stop-color", "flood-color", "lighting-color", "color", "bgcolor")
PRESENTATION_ATTRIBUTES = ("style",) + COLOUR_ATTRIBUTES


def raw_text_elements(text: str, tag: str) -> list[str]:
    """The contents of every <style> or <script> element in a text."""
    pattern = rf"<{tag}\b[^>]*>(.*?)(?:</{tag}(?=[\t\n\f\r />])[^>]*>|\Z)"
    return [match.group(1) for match in re.finditer(pattern, text, flags=re.DOTALL | re.IGNORECASE)]


def attribute_values(text: str, names: tuple[str, ...] | str) -> list[tuple[str, str, bool]]:
    """(name, value, quoted) wherever a text sets one of the attributes: name="…", name='…' or name=….

    `names` is a tuple of attribute names, or a pattern for them.
    """
    which = names if isinstance(names, str) else "|".join(re.escape(name) for name in names)
    pattern = rf"""(?<![\w$-])({which})\s*=\s*(?:\\?(["'])(.*?)\\?\2|([^\s"'`=<>\\]+))"""
    return [
        (match.group(1).lower(), match.group(3) if match.group(2) else match.group(4), bool(match.group(2)))
        for match in re.finditer(pattern, text, flags=re.DOTALL | re.IGNORECASE)
    ]


def markup_css_sources(name: str, text: str) -> list[tuple[str, list[tuple[str, list[tuple[str, str]]]]]]:
    """The CSS in a page, or in markup a script builds: <style> elements, style attributes, colour attributes."""
    sources = [(f"{name} <style>", css_rules(block)) for block in raw_text_elements(text, "style")]
    inline = [("style attribute", css_declarations(value)) for _, value, _ in attribute_values(text, ("style",))]
    inline += [
        (f"{attribute} attribute", [(attribute, value)]) for attribute, value, _ in attribute_values(text, COLOUR_ATTRIBUTES)
    ]
    if inline:
        sources.append((f"{name} attributes", inline))
    return sources


# --- script reading for the colour contract ------------------------------------
# A script may move, size and show things. The colour of a state belongs to a
# class in a stylesheet. So what a script may do to presentation is a closed
# list, and everything else is refused. This is a restriction on how scripts
# are written, read from their text; it is not an analysis of what they do when
# they run. Comments and strings are read like code, on purpose: in doubt, red.
#
# What a reading of the text cannot see: a script that hides the word, as in
# element["st" + "yle"], or that is fetched and run from somewhere else at run
# time. The contract is there to stop a second palette arriving by habit, not
# to stop someone who sets out to defeat it.

STYLESHEET_APIS = (
    "insertRule", "replaceSync", "adoptedStyleSheets", "CSSStyleSheet", "attributeStyleMap", "styleSheets",
    "cssText", "setProperty",
)
RUNS_TEXT_AS_CODE = (r"(?<![\w$.])eval\s*\(", r"\bnew\s+Function\b", r"\bdocument\s*\.\s*write(?:ln)?\s*\(", r"\.\s*animate\s*\(")


def script_sources(folder: Path) -> list[tuple[str, str]]:
    """Every piece of script in a UI folder: .js files, <script> elements and on*= handlers in pages."""
    found: list[tuple[str, str]] = []
    for path in sorted(folder.iterdir()):
        if path.suffix == ".js":
            found.append((path.name, path.read_text(encoding="utf-8")))
        elif path.suffix == ".html":
            text = path.read_text(encoding="utf-8")
            for number, block in enumerate(raw_text_elements(text, "script"), 1):
                if block.strip():
                    found.append((f"{path.name} <script> {number}", block))
            for handler, value, _ in attribute_values(text, r"on[a-z]+"):
                found.append((f"{path.name} {handler}=", value))
    return found


def injected_stylesheets(script: str) -> tuple[list[str], list[str]]:
    """(the CSS of every <style> element a script creates, what stops one of them being read).

    One shape can be read: `const x = ….createElement("style")`, then at most
    `x.id = …`, exactly one `x.textContent = `…`;` from a template with nothing
    interpolated, and `….appendChild(x)`. Any other use of the element is
    something this file cannot follow, and is reported.
    """
    css: list[str] = []
    unreadable: list[str] = []
    creations = re.findall(r"""createElement\(\s*(["'`])style\1\s*\)""", script)
    bound = re.findall(
        r"""(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*[\w$.?]*createElement\(\s*(["'`])style\2\s*\)""", script
    )
    if len(bound) != len(creations):
        unreadable.append("a <style> element is created without being bound to a name of its own")
    for name, _ in bound:
        templates: list[str] = []
        for use in re.finditer(rf"""(?<![\w$.\"'`-]){re.escape(name)}(?![\w$\"'`-])""", script):
            before = script[max(0, use.start() - 24):use.start()]
            after = script[use.end():]
            template = re.match(r"\s*\.\s*textContent\s*=\s*`([^`]*)`\s*;", after)
            if template:
                templates.append(template.group(1))
            elif re.search(r"(?:const|let|var)\s+$", before) and re.match(r"\s*=\s*[\w$.?]*createElement\(", after):
                continue
            elif re.match(r"\s*\.\s*id\s*=(?!=)", after):
                continue
            elif re.search(r"appendChild\(\s*$", before) and re.match(r"\s*\)", after):
                continue
            elif re.match(r"""\s*=\s*\\?["']""", after):
                continue  # style="…" in markup, which is read as CSS where the markup is read
            else:
                unreadable.append(f"the <style> element `{name}` is used in a way that cannot be followed: {after[:40]!r}")
        if len(templates) != 1:
            unreadable.append(f"the <style> element `{name}` is filled {len(templates)} times from a fixed template, not once")
        elif "${" in templates[0]:
            unreadable.append(f"the <style> element `{name}` is filled from a template with something interpolated")
        else:
            css.append(templates[0])
    return css, unreadable


def script_offences(script: str, allowed_style_properties: frozenset[str]) -> list[str]:
    """Every way a script reaches presentation outside the closed list."""
    offences: list[str] = []

    # 1. The style object: `.style.<a property on the list>` and nothing else.
    #    Not .style[…], not .style = …, not handing the object on, not a method.
    for match in re.finditer(r"(?:\?\.|\.)\s*style(?![\w$-])", script):
        after = script[match.end():match.end() + 60]
        member = re.match(r"\s*(?:\?\.|\.)\s*([A-Za-z_$][\w$]*)", after)
        if not member:
            offences.append(f"the style object is used some other way than .style.<property>: .style{after[:28]!r}")
        elif member.group(1) not in allowed_style_properties:
            offences.append(f".style.{member.group(1)} is not a property a script may touch")

    # 2. The names of attributes that carry style or colour, as a string or as
    #    a key: setAttribute("fill", …), element["style"], {fill: …}, el("style").
    injected, unreadable = injected_stylesheets(script)
    offences += unreadable
    literals = re.findall(r"""(["'`])(""" + "|".join(PRESENTATION_ATTRIBUTES) + r""")\1""", script)
    for _, word in literals:
        if word != "style":
            offences.append(f'the attribute name "{word}" appears as a string')
    if sum(1 for _, word in literals if word == "style") > len(injected):
        offences.append('"style" appears as a string outside a <style> element that is read as CSS')
    code = script
    for css in injected + raw_text_elements(script, "style"):
        code = code.replace(css, " ")
    for _, value, quoted in attribute_values(code, ("style",)):
        if quoted:
            code = code.replace(value, " ")
    for match in re.finditer(r"(?<![\w$.-])(style|fill|stroke|color|bgcolor)\s*:(?!:)", code):
        offences.append(f"`{match.group(1)}:` is a key or a label named like an attribute that carries style or colour")

    # 3. Stylesheets made or changed from script, and text run as code.
    for api in STYLESHEET_APIS:
        if re.search(rf"(?<![\w$]){re.escape(api)}(?![\w$])", script):
            offences.append(f"{api} is not something a script here may use")
    for pattern in RUNS_TEXT_AS_CODE:
        if re.search(pattern, script):
            offences.append(f"a script matches /{pattern}/")

    # 4. Markup a script builds is read as CSS, so its style and colour
    #    attributes have to be fixed text: nothing interpolated, nothing joined,
    #    whether the value is quoted in the markup or not.
    for name, value, quoted in attribute_values(script, PRESENTATION_ATTRIBUTES):
        joined = quoted and re.search(r"""["'`]\s*\+|\+\s*["'`]|^\s*\+|\+\s*$""", value)
        if "${" in value or joined:
            offences.append(f"{name}=… in markup is put together at run time: {value[:40]!r}")
    return offences


def loaded_from_elsewhere(folder: Path, mount: str) -> list[str]:
    """Stylesheets, scripts and pages that are used without being files in this folder.

    The contract reads the files in the folder. What comes from anywhere else
    is not read, so it may not be loaded.
    """
    def local(reference: str) -> bool:
        return reference.startswith(mount) and "/" not in reference[len(mount):] and (folder / reference[len(mount):]).is_file()

    found: list[str] = []
    for path in sorted(folder.iterdir()):
        if path.suffix not in {".html", ".css", ".js"}:
            continue
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".html":
            for tag in re.findall(r"<script\b[^>]*>", text, flags=re.IGNORECASE):
                sources = [value for _, value, _ in attribute_values(tag, ("src",))]
                if re.search(r"(?<![\w-])src\b", tag, flags=re.IGNORECASE) and not (sources and all(map(local, sources))):
                    found.append(f"{path.name}: {tag}")
            for tag in re.findall(r"<link\b[^>]*>", text, flags=re.IGNORECASE):
                targets = [value for _, value, _ in attribute_values(tag, ("href",))]
                styles = re.search(r"""stylesheet|(?<![\w-])as\s*=\s*["']?style""", tag, flags=re.IGNORECASE)
                if styles and not (targets and all(map(local, targets))):
                    found.append(f"{path.name}: {tag}")
            if re.search(r"<base\b", text, flags=re.IGNORECASE):
                found.append(f"{path.name}: <base> moves every address on the page")
        if path.suffix in {".html", ".js"} and re.search(r"(?<![\w$-])srcdoc\b", text, flags=re.IGNORECASE):
            found.append(f"{path.name}: srcdoc holds a page that is not read")
        if re.search(r"@import\b", css_without_comments(text) if path.suffix == ".css" else text):
            found.append(f"{path.name}: @import")
        if path.suffix in {".html", ".js"}:
            for match in re.finditer(r"(?<![\w$.])import\s*\(([^)]*)\)", text):
                literal = re.fullmatch(r"""\s*(["'])(.*?)\1\s*""", match.group(1))
                if not (literal and local(literal.group(2))):
                    found.append(f"{path.name}: import({match.group(1).strip()[:50]})")
            for match in re.finditer(r"""(?m)^\s*import\s+(?:[^"'`;]*?\sfrom\s+)?(["'])(.*?)\1""", text):
                if not local(match.group(2)):
                    found.append(f"{path.name}: import from {match.group(2)!r}")
            if re.search(r"\bimportScripts\s*\(|\bnew\s+(?:Shared)?Worker\b", text):
                found.append(f"{path.name}: a worker loads script of its own")
    return found
# --- end of the shared helpers ------------------------------------------------


def _css_sources() -> list[tuple[str, list[tuple[str, list[tuple[str, str]]]]]]:
    """Every place CSS can come from in voicerig/ui, as (where, rules)."""
    sources = []
    for path in sorted(UI_DIR.iterdir()):
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".css":
            sources.append((path.name, css_rules(text)))
        if path.suffix in {".html", ".js"}:
            sources += markup_css_sources(path.name, text)
    for where, script in script_sources(UI_DIR):
        for css in injected_stylesheets(script)[0]:
            sources.append((f"{where} injected <style>", css_rules(css)))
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


# What a script may touch on an element's style object: geometry and layout.
# Nothing on this list can carry a colour, and nothing is on it that no script
# uses.
SCRIPT_STYLE_PROPERTIES = frozenset({"width"})


def test_scripts_reach_presentation_only_through_the_closed_list() -> None:
    """Scripts move and size things; the colour of a state belongs to a class in the stylesheet.

    A list of the ways to set a colour from a script can always be got round by
    the way that is not on it: .style["backgroundColor"], a style object in a
    variable, Object.assign, an attribute set through a helper. So the list is
    of what a script may do, and it is short.
    """
    sources = script_sources(UI_DIR)
    offences = [
        f"{where}: {offence}" for where, script in sources for offence in script_offences(script, SCRIPT_STYLE_PROPERTIES)
    ]
    assert offences == []
    touched = {
        member
        for _, script in sources
        for member in re.findall(r"(?:\?\.|\.)\s*style\s*(?:\?\.|\.)\s*([A-Za-z_$][\w$]*)", script)
    }
    assert touched == SCRIPT_STYLE_PROPERTIES, "a property on the list that no script touches is a leftover"


def test_scripts_do_not_name_a_role() -> None:
    for where, script in script_sources(UI_DIR):
        assert not re.search(r"(?<![\w-])--kaliv-[a-z-]+", script), where


def test_every_stylesheet_and_script_the_page_uses_is_a_file_in_this_folder() -> None:
    """The contract reads this folder. What is loaded from anywhere else is not read."""
    assert loaded_from_elsewhere(UI_DIR, "/ui/") == []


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
