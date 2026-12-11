#!/usr/bin/env python3
"""Rebuild help.html from the app's help text, so the website can never drift from the in-app Help.

    python3 generate_help.py [path/to/MaskLabel]          (default: ../MaskLabel)

Reads  HelpWindow.swift            (the `HelpContent.topics` list: the single source of the help text)
       Sam3VideoPredictor.swift    (Models/, `classBatchSize`: the "up to N classes at a time" number)
       AppKeyboardShortcuts.swift  (the "Fixed shortcuts" list)
       SampleLedger allowance      (MaskLabelPro.swift, the "25 images" number)
Writes help.html next to this script. Only the topics and the left-hand topic list are regenerated; the page head,
the header and the footer are kept from the existing help.html.

Alt texts of screenshots are not in the Swift file, so they live in IMAGE_ALT below. A screenshot with no entry
falls back to its caption (and a warning is printed).
"""
import html
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "MaskLabel"

IMAGE_ALT = {
    "live_polygon_create": "MaskLabel with a green live mask preview over a zebra and the Annotation Editor open",
    "live_pixels_create": "MaskLabel Mask Options panel with Pixels selected over a green donut mask",
    "simplify_polygon1": "Polygon panel on the Points tab with the Simplify button showing 107 to 62 points",
    "simplify_polygon2": "Polygon panel with the Simplify button showing 62 to 40 points on a zebra reflection",
    "live_polygon_edit1": "Polygon panel on the SAM tab with a box drawn and a green preview of the region SAM will add",
    "live_polygon_edit2": "The zebra polygon after applying the SAM addition",
    "live_pixels_edit1": "Brush Polygon panel on the SAM tab with a box and a green preview on a donut Pixels mask",
    "live_pixels_edit2": "The donut Pixels mask after applying the SAM addition",
    "find_objects_with_ai_polygon": "Find Objects with AI results on zebras and their reflections with confidence labels and a Confidence Threshold slider",
    "find_objects_with_ai_pixels": "Find Objects with AI results on a tray of donuts shown as green pixel masks",
    "find_objects_in_folder1": "Find Objects in Folder sheet with a class name, confidence slider and Save as options",
    "find_objects_in_folder2": "Find Objects in Folder progress sheet showing the current image and a list of results",
    "refine_boxes_with_sam1": "Refine Boxes with SAM sheet showing the number of boxes and the options",
    "refine_boxes_with_sam2_1": "Refine Boxes with SAM progress sheet showing the original box and the SAM polygon",
    "browse_images_search_export": "Export Filtered Images to COCO sheet over the Image Browser, with the split ratio, options and Export button",
    "browse_images_search_1": "Image Browser thumbnail grid of zebra images with green mask overlays",
    "customize_shortcuts": "MaskLabel with the Customize Shortcuts panel open on the right, listing each action with its shortcut key",
    "in_app_purchases": "The MaskLabel Pro window: what is free, what Pro adds, the monthly, yearly and one-time plans, and Restore Purchases",
}

VIDEO = ('<figure class="shot"><video controls muted loop playsinline preload="metadata" poster="masklabel_poster.webp" '
         'width="1920" height="1080" aria-label="MaskLabel demo video: the live mask preview follows the mouse, and masks appear as you click">\n'
         '<source src="masklabel_web.webm" type="video/webm">\n<source src="masklabel_web.mp4" type="video/mp4">\n'
         "Your browser can't play this video.\n</video></figure>")


# ---------------------------------------------------------------- reading the Swift DSL

def tokenize(src):
    """Strings, brackets, `.name` calls and `key:` labels. Everything else (comments, whitespace) is dropped."""
    tokens, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if src.startswith("//", i):
            i = src.find("\n", i)
            i = n if i < 0 else i
        elif c == '"':
            j = i + 1
            while src[j] != '"':
                j += 2 if src[j] == "\\" else 1
            tokens.append(("str", src[i + 1:j]))
            i = j + 1
        elif c in "()[],{}":
            tokens.append((c, c))
            i += 1
        elif c == "." and re.match(r"\.[A-Za-z]", src[i:i + 2]):
            m = re.match(r"\.([A-Za-z_]\w*)", src[i:])
            tokens.append(("dot", m.group(1)))
            i += m.end()
        elif c.isalpha() or c == "_":
            m = re.match(r"[A-Za-z_][\w.]*", src[i:])
            tokens.append(("id", m.group(0)))
            i += m.end()
        else:
            i += 1
    return tokens


# Values the Swift help text interpolates (`\\(Name)`), read from the app's sources in main().
SUBSTITUTIONS = {}


def swift_string(raw, allowance):
    raw = raw.replace("\\(SampleLedger.allowance)", str(allowance))
    for name, value in SUBSTITUTIONS.items():
        raw = raw.replace("\\(" + name + ")", str(value))
    if "\\(" in raw:   # an interpolation this script doesn't know would end up on the page as code text
        print("WARNING: unresolved interpolation in help text:", raw[raw.index("\\("):][:60], file=sys.stderr)
    return re.sub(r"\\(.)", lambda m: {"n": "\n"}.get(m.group(1), m.group(1)), raw)


class Parser:
    def __init__(self, tokens, allowance, fixed):
        self.t, self.p, self.allowance, self.fixed = tokens, 0, allowance, fixed

    def peek(self):
        return self.t[self.p] if self.p < len(self.t) else ("eof", "")

    def take(self):
        tok = self.t[self.p]
        self.p += 1
        return tok

    def skip_to_close(self, open_kind, close_kind):
        depth = 1
        while depth:
            kind = self.take()[0]
            depth += (kind == open_kind) - (kind == close_kind)

    def strings_list(self):
        """[ "a", "b", ... ]  or  AppKeyboardShortcuts.fixed.map { ... } (the fixed shortcuts)."""
        if self.peek()[0] == "id":                              # AppKeyboardShortcuts.fixed.map { ... }
            self.take()
            self.take()                                         # {
            self.skip_to_close("{", "}")
            return [f"[[{k}]] {d}" for k, d in self.fixed]
        self.take()                                             # [
        items = []
        while self.peek()[0] != "]":
            kind, value = self.take()
            if kind == "str":
                items.append(swift_string(value, self.allowance))
        self.take()
        return items

    def block(self):
        kind = self.take()[1]
        self.take()                                             # (
        if kind in ("body", "note", "tip", "code"):
            args = [swift_string(self.take()[1], self.allowance)]
        elif kind == "heading":
            text = swift_string(self.take()[1], self.allowance)
            anchor = None
            while self.peek()[0] != ")":
                tok = self.take()
                if tok[0] == "str":
                    anchor = swift_string(tok[1], self.allowance)
            args = [text, anchor or slug(text)]
        elif kind in ("steps", "bullets"):
            args = [self.strings_list()]
        elif kind in ("image", "video"):
            args = [swift_string(self.take()[1], self.allowance)]
            while self.peek()[0] != "str":
                self.take()
            args.append(swift_string(self.take()[1], self.allowance))
        elif kind == "details":
            args = [swift_string(self.take()[1], self.allowance)]
            while self.peek()[0] != "[":
                self.take()
            args.append(self.blocks())
        else:
            raise ValueError(f"unknown block .{kind}")
        while self.peek()[0] != ")":
            self.take()
        self.take()                                             # )
        return (kind, args)

    def blocks(self):
        self.take()                                             # [
        out = []
        while self.peek()[0] != "]":
            if self.peek()[0] == "dot":
                out.append(self.block())
            else:
                self.take()                                     # the commas
        self.take()
        return out

    def topics(self):
        out = []
        while self.p < len(self.t):
            if self.take() == ("id", "HelpTopic"):
                topic = {}
                self.take()                                     # (
                while self.peek() != ("id", "blocks"):
                    tok = self.take()
                    if tok[0] == "id" and tok[1] in ("id", "group", "title"):
                        topic[tok[1]] = swift_string(self.take()[1], self.allowance)
                self.take()
                topic["blocks"] = self.blocks()
                out.append(topic)
        return out


def slug(text):
    return "-".join(re.findall(r"[^\W_]+", text.lower()))


# ---------------------------------------------------------------- writing the HTML

def typography(text):
    """Curly apostrophes and quotes in running text (code spans are kept exact by the caller)."""
    text = text.replace("'", "\u2019")
    return re.sub(r'"([^"]*)"', "\u201c\\1\u201d", text)


def inline(text):
    out, bold = [], False
    pos = 0
    pattern = re.compile(r"\*\*|\*([^*]+)\*|\[\[(.*?)\]\]|\{\{(.*?)\}\}|<<(.*?)>>|`([^`]*)`")
    for m in pattern.finditer(text):
        out.append(html.escape(typography(text[pos:m.start()]), quote=False))
        pos = m.end()
        if m.group(0) == "**":
            out.append("</strong>" if bold else "<strong>")
            bold = not bold
        elif m.group(1) is not None:
            out.append(f"<em>{html.escape(typography(m.group(1)), quote=False)}</em>")
        elif m.group(2) is not None:
            out.append(f"<kbd>{html.escape(m.group(2), quote=False)}</kbd>")
        elif m.group(3) is not None:
            out.append(f'<span class="menu">{html.escape(typography(m.group(3)), quote=False)}</span>')
        elif m.group(4) is not None:
            label, _, target = m.group(4).partition("|")
            href = target.split("#")[-1]
            out.append(f'<a href="#{href}">{html.escape(typography(label), quote=False)}</a>')
        else:
            out.append(f"<code>{html.escape(m.group(5), quote=False)}</code>")
    out.append(html.escape(typography(text[pos:]), quote=False))
    return "".join(out)


def render(block):
    kind, a = block
    if kind == "body":
        return f"<p>{inline(a[0])}</p>"
    if kind == "heading":
        return f'<h3 id="{a[1]}">{inline(a[0])}</h3>'
    if kind in ("steps", "bullets"):
        tag = "ol" if kind == "steps" else "ul"
        return f"<{tag}>" + "".join(f"<li><p>{inline(x)}</p></li>" for x in a[0]) + f"</{tag}>"
    if kind in ("note", "tip"):
        return f'<aside class="{kind}"><b>{kind.title()}</b><p>{inline(a[0])}</p></aside>'
    if kind == "code":
        return f"<pre><code>{html.escape(a[0], quote=False)}</code></pre>"
    if kind == "details":
        return f"<details><summary>{inline(a[0])}</summary>" + "".join(render(b) for b in a[1]) + "</details>"
    if kind == "video":
        return VIDEO
    if kind == "image":
        name = a[0]
        if name not in IMAGE_ALT:
            print(f"warning: no alt text for screenshot {name}; using its caption", file=sys.stderr)
        alt = html.escape(IMAGE_ALT.get(name, re.sub(r"<<|>>|\*\*|\[\[|\]\]", "", a[1])), quote=True)
        return (f'<figure class="shot"><img src="img/help/{name}.webp" width="1440" height="900" loading="lazy" '
                f'alt="{alt}"><figcaption>{inline(a[1])}</figcaption></figure>')
    raise ValueError(kind)


def main():
    swift = (APP / "HelpWindow.swift").read_text(encoding="utf-8")
    start = swift.index("private enum HelpContent")
    region = swift[start:swift.index("\n}\n", start)]
    allowance = int(re.search(r"static let allowance = (\d+)", (APP / "MaskLabelPro.swift").read_text(encoding="utf-8")).group(1))
    SUBSTITUTIONS["Sam3VideoPredictor.classBatchSize"] = int(re.search(
        r"static let classBatchSize = (\d+)", (APP / "Models" / "Sam3VideoPredictor.swift").read_text(encoding="utf-8")).group(1))
    shortcuts = (APP / "AppKeyboardShortcuts.swift").read_text(encoding="utf-8")
    block = shortcuts[shortcuts.index("static let fixed"):]
    block = block[:block.index("\n    ]")]
    fixed = [(swift_string(k, allowance), swift_string(d, allowance))
             for k, d in re.findall(r'keys: "((?:\\.|[^"\\])*)",\s*description: "((?:\\.|[^"\\])*)"', block)]

    topics = Parser(tokenize(region), allowance, fixed).topics()

    page = (HERE / "help.html").read_text(encoding="utf-8")
    head = page[:page.index('<aside class="toc"')]
    tail = page[page.index("</main>"):]

    toc_html, last_group = ["<aside class=\"toc\" aria-label=\"Help topics\">"], None
    for t in topics:
        if t["group"] != last_group:
            if last_group is not None:
                toc_html.append("</ul>")
            toc_html.append(f'<p class="grp">{html.escape(t["group"])}</p><ul>')
            last_group = t["group"]
        toc_html.append(f'<li><a href="#{t["id"]}">{html.escape(t["title"])}</a></li>')
    toc_html.append("</ul></aside>")

    sections = []
    for t in topics:
        body = "\n".join(render(b) for b in t["blocks"])
        heads = [b[1] for b in t["blocks"] if b[0] == "heading"]
        if len(heads) >= 2:     # same rule as the app's "On this page" list
            links = "".join(f'<li><a href="#{a}">{inline(x)}</a></li>' for x, a in heads)
            nav = f'<nav class="onpage" aria-label="On this page"><p>On this page</p><ul>{links}</ul></nav>'
            body = nav + "\n" + body
        sections.append(f'<section class="topic" id="{t["id"]}"><h2>{html.escape(t["title"])}</h2>{body}</section>')

    out = (head + "".join(toc_html) + "\n<main>\n"
           "<!-- Generated from HelpWindow.swift by generate_help.py - edit the Swift file, then re-run the script. -->\n"
           "<h1>MaskLabel Help</h1>\n" + "\n".join(sections) + "\n" + tail)
    (HERE / "help.html").write_text(out, encoding="utf-8")
    print(f"{len(topics)} topics, {sum(len(t['blocks']) for t in topics)} blocks, {len(out)//1024} KB")


if __name__ == "__main__":
    main()
