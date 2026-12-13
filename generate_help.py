#!/usr/bin/env python3
"""Rebuild help.html from the app's help text, so the website can never drift from the in-app Help.

    python3 Tools/generate_help.py [path/to/MaskLabel]          (default: ../MaskLabel; writes ../masklabel.com/help.html)

Reads  HelpWindow.swift            (the `HelpContent.topics` list: the single source of the help text)
       Sam3VideoPredictor.swift    (Models/, `classBatchSize`: the "up to N classes at a time" number)
       AppKeyboardShortcuts.swift  (the "Fixed shortcuts" list)
       SampleLedger allowance      (MaskLabelPro.swift, the "25 images" number)
Run with --check to write nothing and fail (exit 1) when help.html or the app's copy is out of date with HelpWindow.swift.
Writes masklabel.com/help.html (the script lives in Tools/, outside the published site folder). Only the topics and the left-hand topic list are regenerated; the page head,
the header and the footer are kept from the existing help.html.
Also writes the app's own copy of the same page: MaskLabel/Resources/Help/index.html (no site header or footer), and copies the site's
style.css, help.css, help.js, fonts, screenshots, poster and demo video (masklabel_web.mp4) next to it, so the Help window in the app (a WKWebView) is the same page as the website.
help-app.css and help-app.js in that folder are the only hand-written files there (app-only layout tweaks and the bridge to the Help window).

Alt texts of screenshots are not in the Swift file, so they live in IMAGE_ALT below. A screenshot with no entry
falls back to its caption (and a warning is printed).
"""
import html
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE.parent / "masklabel.com"      # the website folder; help.html is read from and written to it
CHECK_ONLY = "--check" in sys.argv          # python3 generate_help.py --check: write nothing, fail if a generated file is stale
_paths = [a for a in sys.argv[1:] if not a.startswith("--")]
APP = Path(_paths[0]) if _paths else HERE.parent / "MaskLabel"
STALE = []                                   # generated files that differ from what the Swift text produces (--check)


def emit(path, text):
    """Writes `text` to `path`; with --check, only records the file when it is not up to date."""
    if CHECK_ONLY:
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            STALE.append(path)
    else:
        path.write_text(text, encoding="utf-8")
APP_HELP = APP / "Resources" / "Help"   # the app's copy of the help page (a folder reference in the Xcode project)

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
    "open_recent": "The Open Recent list over a zebra image, with each folder's image counts and split",
    "annotation_editor": "The Annotation Editor with ze typed in the name field and the class list narrowed to zebra, Zenometridae and zeolite, each with its class number",
    "layers_table": "The Layers table on a cell image: many rows named cell, each with a sparkles button and an eye icon, with Convert Boxes with AI below",
    "classes_unused": "The Classes list with its colors, and the Unused Classes list below it with Remove All and a Find Objects with AI button",
    "display_options": "The Display Options panel with the Image sliders, the Masks settings and the Behavior switches, beside a donut photo",
    "edit_split": "The Image Browser in Edit Split mode, filtered to zebra, with eight selected images framed in blue and the selection bar above the grid",
    "export_yolo_sheet": "The Export to YOLO sheet over the Image Browser, with the split ratio bar, the options and the Export button",
    "find_objects_folder_done1": "Find Objects in Folder Done screen with the totals, a skipped image that was open with unsaved edits, and a greyed-out Run Again button",
    "find_objects_folder_done2": "The same Done screen after the image was saved, with the Run Again on 1 Image button available",
    "find_objects_folder_done3": "The Done screen after Run Again: one image searched, with its SAM features taken from the cache",
    "in_app_purchases": "The MaskLabel Pro window: what is free, what Pro adds, the monthly, yearly and one-time plans, and Restore Purchases",
}

VIDEO = ('<figure class="shot"><video controls muted loop playsinline preload="metadata" poster="masklabel_poster.webp" '
         'width="1920" height="1080" aria-label="MaskLabel demo video: the live mask preview follows the mouse, a click makes a polygon, and a box on the SAM tab shows what SAM would add">\n'
         '<source src="masklabel_web.webm" type="video/webm">\n<source src="masklabel_web.mp4" type="video/mp4">\n'
         "Your browser can't play this video.\n</video></figure>")

# In the app the demo is the website's own masklabel_web.mp4, copied next to index.html (the app plays the mp4 only).
APP_VIDEO = ('<figure class="shot"><video controls muted loop playsinline preload="metadata" poster="masklabel_poster.webp" '
             'width="1920" height="1080" aria-label="MaskLabel demo video: the live mask preview follows the mouse, a click makes a polygon, and a box on the SAM tab shows what SAM would add">\n'
             '<source src="masklabel_web.mp4" type="video/mp4">\nThe video is not available.\n</video></figure>')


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


def render(block, app=False):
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
        return f"<details><summary>{inline(a[0])}</summary>" + "".join(render(b, app) for b in a[1]) + "</details>"
    if kind == "video":
        return APP_VIDEO if app else VIDEO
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

    page = (SITE / "help.html").read_text(encoding="utf-8")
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

    sections, app_sections = [], []
    for t in topics:
        body = "\n".join(render(b) for b in t["blocks"])
        app_body = "\n".join(render(b, True) for b in t["blocks"])
        heads = [b[1] for b in t["blocks"] if b[0] == "heading"]
        if len(heads) >= 2:     # same rule as the app's "On this page" list
            links = "".join(f'<li><a href="#{a}">{inline(x)}</a></li>' for x, a in heads)
            nav = f'<nav class="onpage" aria-label="On this page"><p>On this page</p><ul>{links}</ul></nav>'
            body = nav + "\n" + body
            app_body = nav + "\n" + app_body
        sections.append(f'<section class="topic" id="{t["id"]}"><h2>{html.escape(t["title"])}</h2>{body}</section>')
        app_sections.append(f'<section class="topic" id="{t["id"]}"><h2>{html.escape(t["title"])}</h2>{app_body}</section>')

    out = (head + "".join(toc_html) + "\n<main>\n"
           "<!-- Generated from HelpWindow.swift by generate_help.py - edit the Swift file, then re-run the script. -->\n"
           "<h1>MaskLabel Help</h1>\n" + "\n".join(sections) + "\n" + tail)
    emit(SITE / "help.html", out)
    print(f"{len(topics)} topics, {sum(len(t['blocks']) for t in topics)} blocks, {len(out)//1024} KB")
    ok = check(out)
    write_app_page("".join(toc_html), app_sections)
    if CHECK_ONLY and STALE:
        for path in STALE:
            print(f"STALE: {path}", file=sys.stderr)
        print("The help pages are out of date with HelpWindow.swift: run  python3 masklabel.com/generate_help.py", file=sys.stderr)
        sys.exit(1)
    if not (ok and check_app()):
        sys.exit(1)
    if CHECK_ONLY:
        print("help pages are up to date")


APP_HEAD = ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light dark">'
            '<title>MaskLabel Help</title>'
            '<link rel="stylesheet" href="style.css"><link rel="stylesheet" href="help.css"><link rel="stylesheet" href="help-app.css">'
            '</head><body><div class="wrap"><div class="help">\n')
APP_TAIL = '\n</main>\n</div></div>\n<script src="help.js"></script><script src="help-app.js"></script>\n</body></html>\n'


def sync(src, dst):
    """Copies src to dst when they differ."""
    if not dst.exists() or dst.read_bytes() != src.read_bytes():
        if CHECK_ONLY:
            STALE.append(dst)
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)


def write_app_page(toc, sections):
    """MaskLabel/Resources/Help/: the same page as help.html, without the site header and footer, plus the files it uses."""
    if not CHECK_ONLY:
        APP_HELP.mkdir(parents=True, exist_ok=True)
    page = (APP_HEAD + toc + "\n<main>\n<!-- Generated from HelpWindow.swift by generate_help.py - edit the Swift file, then re-run the script. -->\n"
            "<h1>MaskLabel Help</h1>\n" + "\n".join(sections) + APP_TAIL)
    emit(APP_HELP / "index.html", page)
    for name in ("style.css", "help.css", "help.js", "masklabel_poster.webp", "masklabel_web.mp4"):
        sync(SITE / name, APP_HELP / name)
    for font in (SITE / "fonts").glob("*.woff2"):
        sync(font, APP_HELP / "fonts" / font.name)
    shots = {p.name for p in (SITE / "img" / "help").glob("*.webp")}
    for name in shots:
        sync(SITE / "img" / "help" / name, APP_HELP / "img" / "help" / name)
    for stale in (APP_HELP / "img" / "help").glob("*.webp"):     # a screenshot removed from the site goes from the app too
        if stale.name not in shots:
            if CHECK_ONLY:
                STALE.append(stale)
            else:
                stale.unlink()
    if not CHECK_ONLY:
        print(f"app page written: {APP_HELP / 'index.html'}")


def check_app():
    """The app's copy must be complete: every file the page loads is there (a missing one would show as a broken page)."""
    page = (APP_HELP / "index.html").read_text(encoding="utf-8")
    problems = []
    for need in ("help-app.css", "help-app.js", "masklabel_web.mp4", "masklabel_poster.webp"):
        if not (APP_HELP / need).exists():
            problems.append(f"missing hand-written file: {APP_HELP / need}")
    for ref in sorted(set(re.findall(r'(?:src|href|poster)="((?:img|fonts)/[^"]+|[\w-]+\.(?:css|js|webp))"', page))):
        if not (APP_HELP / ref).exists():
            problems.append(f"the app page uses a file that is not in {APP_HELP}: {ref}")
    for p in problems:
        print("ERROR:", p, file=sys.stderr)
    if not problems:
        print("checks passed: the app page has every file it uses")
    return not problems


def check(page):
    """Fails the run when the page links to a missing anchor or shows a screenshot that is missing on the web."""
    problems = []
    ids = set(re.findall(r'id="([^"]+)"', page))
    for target in sorted(set(re.findall(r'href="#([^"]+)"', page))):
        if target not in ids:
            problems.append(f"link to a missing anchor: #{target}")
    for src in sorted(set(re.findall(r'src="(img/help/[^"]+\.webp)"', page))):
        name = Path(src).stem
        if not (SITE / src).exists():
            problems.append(f"missing web image: {src}")
    for p in problems:
        print("ERROR:", p, file=sys.stderr)
    if not problems:
        print("checks passed: anchors resolve, screenshots exist on the web")
    return not problems


if __name__ == "__main__":
    main()
