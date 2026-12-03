# Presentation (Marp)

The slides are a single Markdown file, [slides.md](slides.md), written for
[Marp](https://marp.app/). Figures are in [assets/](assets/).

## Edit and preview
1. Install VS Code and the extension **Marp for VS Code** (`marp-team.marp-vscode`).
2. Open `slides.md` → button *Open Preview to the Side* (top right).
3. Export: command palette (`Ctrl+Shift+P`) → **Marp: Export Slide Deck…** → PDF, PPTX or HTML.

## Syntax in short
- A line with `---` starts a new slide.
- `## Title` is the slide title; normal Markdown for lists, tables, code blocks.
- Images: `![w:1000](assets/file.png)` (width in px), or
  `![bg right:50% fit](assets/file.png)` for an image on the right half of the slide.
- The grey label at the top is a directive in an HTML comment, e.g.
  `<!-- header: "II · Acquisition – Arduino" -->`: it applies from that slide on.
  With an underscore (`<!-- _class: lead -->`) a directive applies only to that slide.
- Any other HTML comment inside a slide is a **speaker note**.
- Formulas: `$...$` inline, `$$...$$` on their own line (LaTeX syntax).
- Global style (fonts, colours, code size): the `style:` block at the top of the file.
- `✍` marks content still to write.

## Regenerate the figures
Run from the `PC` folder:

```powershell
.venv\Scripts\python.exe scripts\plot_currents_json.py --db eciu_current_2 --collection exp2_1108 --save ..\Presentation\assets\exp2_currents.png --no-show
```
```powershell
$env:MPLBACKEND="Agg"; .venv\Scripts\python.exe scripts\spectrum.py --db eciu_current_2 --collection exp2_1108 --field current1 --save ..\Presentation\assets\exp2_spectrum.png
```
```powershell
.venv\Scripts\python.exe scripts\analyse_exp.py --db eciu_current_2 --collection exp2_1108 --out ..\Presentation\assets\exp2 --no-show
```
```powershell
.venv\Scripts\python.exe ..\Presentation\make_network.py ..\Presentation\assets\network.svg
```
```powershell
& "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" --headless --disable-gpu --force-device-scale-factor=2 --window-size=1280,600 --screenshot="$PWD\..\Presentation\assets\network.png" "file:///$PWD/../Presentation/assets/network.svg"
```

`assets/wiring.png` is a copy of `Arduino/wiring.png` (made by `Arduino/docs/make_wiring.py`).

## Export from the command line (optional, needs Node.js)
```powershell
npx @marp-team/marp-cli slides.md --pdf --allow-local-files      # from the Presentation folder
```
