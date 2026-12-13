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
from html import unescape
from html.parser import HTMLParser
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
# strings and url(…) are kept whole, a comment outside them is a space,
# at-rules that group rules are entered, and a rule is a selector with a list
# of declarations.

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


UNQUOTED_URL = re.compile(r"url\(\s*(?![\"'\s])", flags=re.IGNORECASE)
# What CSS counts as whitespace: space, tab, line feed, carriage return, form
# feed. Python's isspace(), strip() and split() count more (a no-break space,
# an em space, a vertical tab, a line separator). To a browser those are part
# of the name they stand next to.
CSS_WHITESPACE = " \t\n\r\f"


def css_read(css: str) -> tuple[str, str]:
    """(the CSS with every comment made a space, the same with the inside of strings and url(…) blanked).

    This is how a browser divides the text, as far as the contract needs it.
    A comment is not a comment inside a quoted string or an unquoted url(…),
    so a rule cannot be hidden between two strings that hold /* and */. A
    comment elsewhere separates what stands on either side of it, so it
    becomes a space and not nothing. And a backslash can spell any name
    (\\6d agenta is magenta, --\\62 g is --bg), so outside a quoted string it
    is refused, as is a string or a comment that is never closed, and a
    character that Python takes for whitespace and CSS does not.
    """
    clean: list[str] = []
    shape: list[str] = []
    position = 0
    while position < len(css):
        char = css[position]
        unquoted_url = char in "uU" and UNQUOTED_URL.match(css, position)
        if char in "\"'":
            end = position + 1
            while end < len(css) and css[end] != char:
                if css[end] == "\n":
                    raise ValueError(f"a string is not closed on its line: {css[position:position + 40]!r}")
                end += 2 if css[end] == "\\" else 1
            if end >= len(css):
                raise ValueError(f"a string is never closed: {css[position:position + 40]!r}")
            clean.append(css[position:end + 1])
            shape.append(char + "\0" * (end - position - 1) + char)
            position = end + 1
        elif unquoted_url and (position == 0 or not re.match(r"[\w-]", css[position - 1])):
            end = css.find(")", position)
            if end == -1 or "\\" in css[position:end]:
                raise ValueError(f"a url(…) that cannot be read: {css[position:position + 40]!r}")
            clean.append(css[position:end + 1])
            shape.append("url(" + "\0" * (end - position - 4) + ")")
            position = end + 1
        elif css.startswith("/*", position):
            end = css.find("*/", position + 2)
            if end == -1:
                raise ValueError(f"a comment is never closed: {css[position:position + 40]!r}")
            clean.append(" " * (end + 2 - position))
            shape.append(" " * (end + 2 - position))
            position = end + 2
        elif char == "\\":
            raise ValueError(f"a backslash outside a quoted string: {css[max(0, position - 20):position + 20]!r}")
        elif char.isspace() and char not in CSS_WHITESPACE:
            raise ValueError(f"whitespace that CSS does not count as whitespace: {css[max(0, position - 20):position + 20]!r}")
        else:
            clean.append(char)
            shape.append(char)
            position += 1
    return "".join(clean), "".join(shape)


def _declarations(clean: str, shape: str) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    start = 0
    depth = 0
    for position in range(len(shape) + 1):
        char = shape[position] if position < len(shape) else ";"
        if char == "(":
            depth += 1
        elif char == ")":
            depth = max(0, depth - 1)
        if (char == ";" and depth == 0) or position == len(shape):
            colon = shape.find(":", start, position)
            name = clean[start:colon].strip() if colon != -1 else ""
            if name:
                value = " ".join(clean[colon + 1:position].split())
                found.append((name if name.startswith("--") else name.lower(), value))
            start = position + 1
    return found


def css_declarations(body: str) -> list[tuple[str, str]]:
    """`a: b; c: d` as [(a, b), (c, d)]; a semicolon or a colon inside a string or inside brackets divides nothing."""
    return _declarations(*css_read(body))


def css_rules(css: str) -> list[tuple[str, list[tuple[str, str]]]]:
    """Every block in source order as (prelude, its own declarations).

    A block may hold declarations and other blocks side by side: a nested
    rule (`.a { color: x; & span { … } }`), a conditional inside a rule, or a
    margin box inside @page. A browser applies both, so both are read: the
    block's own declarations, wherever they stand between the blocks it
    holds, and then each of those blocks the same way. A block that only
    groups others, like @media at the top level, has none of its own and is
    not listed.
    """
    clean, shape = css_read(css)
    rules: list[tuple[str, list[tuple[str, str]]]] = []

    def walk(start: int, stop: int, prelude: str | None) -> None:
        listed_at = len(rules)
        own_clean: list[str] = []
        own_shape: list[str] = []
        item = start  # where the declaration, or the prelude of the next block, begins
        cursor = start
        holds_blocks = False
        while cursor < stop:
            if shape[cursor] == ";":
                own_clean.append(clean[item:cursor + 1])
                own_shape.append(shape[item:cursor + 1])
                item = cursor + 1
            elif shape[cursor] == "{":
                depth = 1
                end = cursor + 1
                while end < stop and depth:
                    depth += {"{": 1, "}": -1}.get(shape[end], 0)
                    end += 1
                walk(cursor + 1, end - 1 if depth == 0 else stop, " ".join(clean[item:cursor].split()))
                holds_blocks = True
                item = cursor = end
                continue
            cursor += 1
        own_clean.append(clean[item:stop])
        own_shape.append(shape[item:stop])
        declarations = _declarations("".join(own_clean), "".join(own_shape))
        if prelude is not None and (declarations or not holds_blocks):
            rules.insert(listed_at, (prelude, declarations))

    walk(0, len(shape), None)
    return rules


def colours_in(value: str) -> tuple[list[str], list[str]]:
    """(RRGGBB of every colour literal in a CSS value, everything that names a colour another way)."""
    value = re.sub(r"url\([^)]*\)", " ", value)
    value = re.sub(r"\"[^\"]*\"|'[^']*'", " ", value)
    value = re.sub(r"var\(\s*--[A-Za-z0-9_-]+\s*", "var(", value)
    literals: list[str] = []
    refused: list[str] = []
    if "\\" in value:
        refused.append("a backslash, which can spell any colour")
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
# A page is read twice. Once by an HTML parser, which knows what a tag and an
# attribute are: a ">" inside a quoted value does not end the tag, a name may
# be written in any case, and &#x6d; is an m. And once as plain text, with
# patterns that follow how a browser reads it, which is also how markup that a
# script builds is read. What either reader finds is held to the contract, and
# a page the two readers do not divide the same way is refused.

COLOUR_ATTRIBUTES = ("fill", "stroke", "stop-color", "flood-color", "lighting-color", "color", "bgcolor")
PRESENTATION_ATTRIBUTES = ("style",) + COLOUR_ATTRIBUTES
BODY_COLOUR_ATTRIBUTES = ("text", "link", "vlink", "alink")


class PageReader(HTMLParser):
    """Start tags with their attributes, and the text of <style> and <script> elements."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: list[tuple[str, list[tuple[str, str]]]] = []
        self.raw: dict[str, list[str]] = {"style": [], "script": []}
        self._inside = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.append((tag, [(name, value or "") for name, value in attrs]))
        if tag in self.raw:
            self.raw[tag].append("")
            self._inside = tag

    def handle_endtag(self, tag: str) -> None:
        if tag == self._inside:
            self._inside = ""

    def handle_data(self, data: str) -> None:
        if self._inside:
            self.raw[self._inside][-1] += data


def read_page(text: str) -> PageReader:
    page = PageReader()
    page.feed(text)
    page.close()
    return page


def raw_text_elements(text: str, tag: str) -> list[str]:
    """The contents of every <style> or <script> element in a text, read as text."""
    pattern = rf"<{tag}\b[^>]*>(.*?)(?:</{tag}(?=[\t\n\f\r />])[^>]*>|\Z)"
    return [match.group(1) for match in re.finditer(pattern, text, flags=re.DOTALL | re.IGNORECASE)]


def attribute_values(text: str, names: tuple[str, ...] | str) -> list[tuple[str, str, bool]]:
    """(name, value, quoted) wherever a text sets one of the attributes: name="…", name='…' or name=….

    `names` is a tuple of attribute names, or a pattern for them. Names are
    matched in any case. Values are as written; the caller decodes entities.
    """
    which = names if isinstance(names, str) else "|".join(re.escape(name) for name in names)
    pattern = rf"""(?<![\w$-])({which})\s*=\s*(?:\\?(["'])(.*?)\\?\2|([^\s"'`=<>\\]+))"""
    return [
        (match.group(1).lower(), match.group(3) if match.group(2) else match.group(4), bool(match.group(2)))
        for match in re.finditer(pattern, text, flags=re.DOTALL | re.IGNORECASE)
    ]


def page_problems(text: str) -> list[str]:
    """What makes a page read differently to the two readers, or end a script where it does not seem to."""
    problems: list[str] = []
    parsed = read_page(text)
    for tag in ("script", "style"):
        as_text = len(re.findall(rf"<{tag}\b", text, flags=re.IGNORECASE))
        if as_text != len(parsed.raw[tag]):
            problems.append(f"{as_text} <{tag}> start tags in the text, {len(parsed.raw[tag])} elements to the parser")
    if any("<!--" in block for block in raw_text_elements(text, "script") + parsed.raw["script"]):
        problems.append("a <script> holds '<!--', after which it need not end at the next </script>")
    return problems


def markup_css_sources(
    name: str, text: str, page: bool = False
) -> list[tuple[str, list[tuple[str, list[tuple[str, str]]]]]]:
    """The CSS in a page, or in markup a script builds: <style> elements, style attributes, colour attributes.

    Attribute values are read as written and with their entities decoded.
    With `page`, the parser's reading is added, and with it the attributes
    that only mean a colour on one element: <body text link vlink alink> and
    <meta name="theme-color" content>.
    """
    sources = [(f"{name} <style>", css_rules(block)) for block in raw_text_elements(text, "style")]
    inline: list[tuple[str, list[tuple[str, str]]]] = []
    for _, value, _ in attribute_values(text, ("style",)):
        inline += [("style attribute", css_declarations(reading)) for reading in sorted({value, unescape(value)})]
    for attribute, value, _ in attribute_values(text, COLOUR_ATTRIBUTES):
        inline += [(f"{attribute} attribute", [(attribute, reading)]) for reading in sorted({value, unescape(value)})]
    if page:
        parsed = read_page(text)
        sources += [(f"{name} <style>, parsed", css_rules(block)) for block in parsed.raw["style"]]
        for tag, attributes in parsed.tags:
            names_a_colour = tag == "meta" and any(key == "name" and "color" in value.lower() for key, value in attributes)
            for attribute, value in attributes:
                if attribute == "style":
                    inline.append(("style attribute, parsed", css_declarations(value)))
                elif attribute in COLOUR_ATTRIBUTES or (tag == "body" and attribute in BODY_COLOUR_ATTRIBUTES):
                    inline.append((f"{attribute} attribute, parsed", [(attribute, value)]))
                elif names_a_colour and attribute == "content":
                    inline.append(("meta content, parsed", [("content", value)]))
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
# What a reading of the text cannot see: a name that is put together when the
# script runs (element["st" + "yle"], a string escape, a name that comes from
# data), and code that is fetched and run from somewhere else. The contract is
# there to stop a second palette arriving by habit, not to stop someone who
# sets out to defeat it.

REFUSED_NAMES = (
    # stylesheets made or changed from script
    "insertRule", "replaceSync", "adoptedStyleSheets", "CSSStyleSheet", "attributeStyleMap", "styleSheets",
    "cssText", "cssRules", "setProperty", "registerProperty", "addModule",
    # colour without CSS: rich-text commands, drawing on a canvas, and what <body> had before CSS
    "execCommand", "getContext", "fillStyle", "strokeStyle", "vLink", "aLink",
)
REFUSED_PATTERNS = (
    (r"(?<![\w$.])eval\s*\(", "eval runs text as code"),
    (r"\bnew\s+Function\b", "new Function runs text as code"),
    (r"\bdocument\s*\.\s*write(?:ln)?\s*\(", "document.write puts markup on the page that is not read"),
    (r"\.\s*animate\s*\(", ".animate() can set any property"),
    (r"""\bset(?:Timeout|Interval)\s*\(\s*["'`]""", "a timer is given code as text"),
    (r"(?<![\w$.])with\s*\(", "`with` reaches an element's style without naming the element"),
    (r"""createElement(?:NS)?\s*\([^()]*["'`](?i:link|script|base|meta|canvas)["'`]\s*\)""",
     "a script creates an element that loads, redirects or draws"),
    (r"""["'`]\s*(?i:stylesheet)\s*["'`]""", "a script names a stylesheet to load"),
    (r"\bbody\s*\.\s*(?:text|link|background)\s*=(?!=)", "the old colour properties of <body>"),
    (r"""setAttribute(?:NS)?\s*\([^()]*["'`](?i:text|link|vlink|alink|background)["'`]\s*,""",
     "the old colour attributes of <body>"),
    (r"(?i:colou?r)", "a script says colour; the colour of a state belongs to a class in a stylesheet"),
    (r"<!--", "an HTML comment opener in a script"),
)


def script_sources(folder: Path) -> list[tuple[str, str]]:
    """Every piece of script in a UI folder.

    .js files; and in pages, as both readers find them, <script> elements,
    on*= handlers and javascript: addresses.
    """
    found: list[tuple[str, str]] = []
    for path in sorted(folder.iterdir()):
        if path.suffix == ".js":
            found.append((path.name, path.read_text(encoding="utf-8")))
        elif path.suffix == ".html":
            text = path.read_text(encoding="utf-8")
            parsed = read_page(text)
            for number, block in enumerate(raw_text_elements(text, "script") + parsed.raw["script"], 1):
                if block.strip():
                    found.append((f"{path.name} <script> {number}", block))
            for handler, value, _ in attribute_values(text, r"on[a-z]+"):
                found.append((f"{path.name} {handler}=", unescape(value)))
            for tag, attributes in parsed.tags:
                for attribute, value in attributes:
                    address = re.sub(r"[\t\n\r]", "", value).strip().lower()
                    if attribute.startswith("on") or address.startswith("javascript:"):
                        found.append((f"{path.name} <{tag} {attribute}>", value))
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
    #    Not .style[…], not .style = …, not handing the object on, not a method,
    #    and not taken out of the element by destructuring.
    for match in re.finditer(r"(?:\?\.|\.)\s*style(?![\w$-])", script):
        after = script[match.end():match.end() + 60]
        member = re.match(r"\s*(?:\?\.|\.)\s*([A-Za-z_$][\w$]*)", after)
        if not member:
            offences.append(f"the style object is used some other way than .style.<property>: .style{after[:28]!r}")
        elif member.group(1) not in allowed_style_properties:
            offences.append(f".style.{member.group(1)} is not a property a script may touch")
    for group in re.finditer(r"(?<!\$)\{([^{}]*)\}", script):
        if any(re.fullmatch(r"\s*style\s*(?:=(?!=).*)?", part, flags=re.DOTALL) for part in group.group(1).split(",")):
            offences.append(f"`style` is taken out of an object by name: {group.group(0)[:40]!r}")

    # 2. The names of attributes that carry style or colour, in any case, as a
    #    string or as a key: setAttribute("STYLE", …), element["style"],
    #    {fill: …}, el("style").
    injected, unreadable = injected_stylesheets(script)
    offences += unreadable
    literals = re.findall(
        r"""(["'`])(""" + "|".join(PRESENTATION_ATTRIBUTES) + r""")\1""", script, flags=re.IGNORECASE
    )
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
    for match in re.finditer(r"(?<![\w$.-])(style|fill|stroke|color|bgcolor)\s*:(?!:)", code, flags=re.IGNORECASE):
        offences.append(f"`{match.group(1)}:` is a key or a label named like an attribute that carries style or colour")

    # 3. Other ways to a colour, a stylesheet or unread code.
    for name in REFUSED_NAMES:
        if re.search(rf"(?<![\w$]){re.escape(name)}(?![\w$])", script):
            offences.append(f"{name} is not something a script here may use")
    for pattern, why in REFUSED_PATTERNS:
        found = re.search(pattern, script)
        if found:
            offences.append(f"{why}: {found.group(0)[:40]!r}")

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
    is not read, so it may not be loaded. Pages are read by both readers.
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
            for tag, attributes in read_page(text).tags:
                values = dict(reversed(attributes))
                styles = "stylesheet" in values.get("rel", "").lower() or values.get("as", "").lower() == "style"
                if tag == "script" and "src" in values and not local(values["src"]):
                    found.append(f"{path.name}: <script src={values['src']!r}>, as parsed")
                if tag == "link" and styles and not local(values.get("href", "")):
                    found.append(f"{path.name}: <link href={values.get('href', '')!r}>, as parsed")
                if tag == "base":
                    found.append(f"{path.name}: <base> moves every address on the page")
                if "srcdoc" in values:
                    found.append(f"{path.name}: srcdoc holds a page that is not read")
            if re.search(r"<base\b", text, flags=re.IGNORECASE):
                found.append(f"{path.name}: <base> moves every address on the page")
        if path.suffix in {".html", ".js"} and re.search(r"(?<![\w$-])srcdoc\b", text, flags=re.IGNORECASE):
            found.append(f"{path.name}: srcdoc holds a page that is not read")
        if re.search(r"@import\b", css_read(text)[0] if path.suffix == ".css" else text, flags=re.IGNORECASE):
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
            sources += markup_css_sources(path.name, text, page=path.suffix == ".html")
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


def test_the_page_is_divided_the_same_way_by_both_readers() -> None:
    """The page is read by an HTML parser and as text. Where the two see different elements, neither is trusted."""
    problems = [
        f"{path.name}: {problem}"
        for path in sorted(UI_DIR.glob("*.html"))
        for problem in page_problems(path.read_text(encoding="utf-8"))
    ]
    assert problems == []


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
