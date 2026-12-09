---
name: md2pptx
description: >
  Convert a markdown slide deck (e.g. mongodb/SLIDES.md) into an editable,
  KMI-styled 4:3 PowerPoint (.pptx) using this repo's
  `tools/md2pptx/md2pptx.py` (pandoc + generated reference template +
  python-pptx post-processing). Use whenever the user asks to build, generate,
  render or convert slides / SLIDES.md / a markdown deck to PowerPoint or pptx
  in this repo — "make the pptx", "regenerate the slides", "build the deck".
  Do NOT use for Marp decks or PDF output (use the marp skills for those).
---

# md2pptx

Produces a `.pptx` in the KMI course design (taken from the
"Integration Patterns" deck): orange subtitle + grey rule + big blue title on
title/section slides; small grey deck name top-left, blue bold title, Avenir
body text, Consolas code and a grey footer on content slides.

## Inputs

- **Input** (required): path to the source `.md`. Strip a single leading `@`
  (Claude Code adds it for file references).
- **Output** (optional): defaults to `<input without .md>.pptx`. For
  `mongodb/SLIDES.md` the established output is `mongodb/mongodb-slides.pptx`.
- **Header / footer** (optional): normally read from the markdown front matter:

  ```yaml
  ---
  title: MongoDB                     # title slide, big blue
  subtitle: Database Technologies    # title slide, orange line
  header: MongoDB                    # grey text top-left on every content slide
  footer: KMI/Database Technologies  # grey footer on every slide
  ---
  ```

  `--header` / `--footer` on the command line override the front matter.

If no input is given, look for `*/SLIDES.md` in the repo; use it if there is
exactly one (say so), otherwise ask. Never guess silently.

## Steps

1. Ensure the repo-root virtualenv exists (all Python in this repo uses it):
   ```bash
   [ -x .venv/bin/python ] || python3 -m venv .venv
   .venv/bin/pip install -q -r tools/md2pptx/requirements.txt
   ```
   `pandoc` must be on PATH (`brew install pandoc`).
2. Run from the repository root:
   ```bash
   .venv/bin/python tools/md2pptx/md2pptx.py <input.md> -o <output.pptx>
   ```
   Extra options: `--header`, `--footer`, `--slide-level N` (default 2),
   `--keep-reference` (also saves the generated pandoc reference template).
3. If the script fails, show the error verbatim; do not silently edit the
   markdown to make it pass.
4. Report the output path printed by the script (`wrote …`).
5. Optional visual check: `soffice --headless --convert-to pdf <output.pptx>`.
   LibreOffice substitutes Consolas/Avenir, so line heights differ slightly
   from PowerPoint.

## Markdown conventions the converter expects

- `# Heading` = section divider slide, `## Heading` = content slide,
  `---` separates slides.
- Single newlines are hard line breaks and lists need no blank line before
  them (pandoc `hard_line_breaks` + `lists_without_preceding_blankline`).
- Don't add a manual title slide; it is generated from `title`/`subtitle`.
- Tables must be real markdown pipe tables, not text inside a ``` code
  fence (fenced content always stays literal code). Tables get the PowerPoint
  table style "Light Style 1 - Accent 1" (also embedded in the deck and set as
  its default), Avenir 16pt, bold header row and explicit row heights.
- Put a table or image LAST on its slide: pandoc moves any text that follows
  a table/image onto a new, untitled slide.
- Side-by-side content: `:::::: {.columns}` with two `::: {.column}` divs
  (e.g. diagram left, bullets right). Pandoc stacks several tables/images of
  one column on top of each other; the post-processor re-flows such columns
  top-down, so several tables per column are fine.
- Diagrams: hand-written SVG in `<deck>/diagrams/`, rendered with
  `rsvg-convert -w <2x width> x.svg -o x.png`, referenced as `![](diagrams/x.png)`
  (empty alt text - non-empty alt becomes a caption).
- Every slide except the title slide gets a live slide-number field
  (bottom right, on the footer line).
- Overflowing slides are shrunk automatically (down to 55 %). If a slide is
  still too dense (tall ASCII diagrams, long code), suggest splitting it
  rather than editing the source as part of this skill.

## Files

- `tools/md2pptx/md2pptx.py` - the converter.
- `tools/md2pptx/kmi-base.pptx` - KMI theme (masters/layouts, no slides).
  Layout names inside it (`TITLE`, `Title & Bullets Alt`, `Blank Alt`) are
  what the converter clones; don't rename them.
