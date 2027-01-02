# masklabel.com

MaskLabel website. Edit the HTML files directly; nothing is generated.

The app bundles no help: Help ▸ MaskLabel Help and the "?" buttons open https://masklabel.com/help in the default browser. The "?" buttons jump to a section with a `#id` fragment (for example `#round-trip`, `#export-coco`, `#find-objects-folder`, `#refine-boxes`, `#shortcuts`, `#licenses`), so keep those element ids in `help.html` unchanged.

Before a release, `python3 MaskLabelTests/Tools/check_web_sync.py` checks that prices, the free-sample size and the trial length agree between the app and the pages.

`python3 MaskLabelTests/Tools/check_help_anchors.py` checks that every `#id` the app links to (the "?" buttons and Help menu) still exists in `help.html`.
