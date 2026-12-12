# masklabel.com

MaskLabel website.

`help.html` is generated from the app's Help text (`HelpContent` in `MaskLabel/HelpWindow.swift`). To rebuild it, run this in the app project (the folder that contains `MaskLabel/` and `masklabel.com/`):

    python3 masklabel.com/generate_help.py        (or Tools/generate_help.py, if you keep the script there)

The same run also writes the app's own copy of the page, `MaskLabel/Resources/Help/` (`index.html`, plus copies of `style.css`, `help.css`, `help.js`, the fonts, the screenshots and the poster). The Help window in the app is a web view showing that folder, so the app and the website are the same page. Do not edit the generated files in `Resources/Help/`; the only hand-written files there are `help-app.css` (app-only layout tweaks) and `help-app.js` (the bridge to the Help window).

The script also fails if a help link points to a missing anchor, a screenshot is missing on the web (`img/help/`), or the app's copy of the page is incomplete.
