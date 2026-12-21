# The research manuscript

[Original PDF](v7/rounding-visibility-revision-7-minor.pdf) · [LaTeX](v7/manuscript/main.tex) · [Bibliography](v7/manuscript/references.bib) · [Checksums](v7/SHA256SUMS) · [Claim index](../evidence/index.md)

*Which Errors Reveal State Feedback in Stochastic Rounding?* is the author's extended research manuscript (revision 7 with minor corrections). The sixth manuscript, *Pathwise, Distributional and Risk Errors in Stochastic Rounding with State Feedback*, is under review. The public release contains only the later version. It has not replaced the submission. The typesetting options and line numbers carry no publication status.

The original PDF has SHA-256 `f150d995efa25c93d71c893097c2561a52313f5f8ef64f98b4fe1f131fd2bf12`. The [original source inventory](v7/ORIGINAL.sha256) covers the 23 source files and that PDF. The original source tarball had SHA-256 `105c605a79c0bdf0532b0f5e2b992c8e316f6700c213a02e190166f8791e14ac`. Two publisher files are acquired separately. The [distributed inventory](v7/SHA256SUMS) covers the other 21 files, including empty directory markers, and the PDF.

## Build and check the paper alone

Use Linux, Python 3.10+ (standard library), GNU coreutils, TeX Live with pdfLaTeX, BibTeX, latexmk and mathematics packages, and Poppler `pdfinfo`, `pdftotext` and `pdftoppm`. An installation of TeX Live with the recommended and extra LaTeX packages, science and extra fonts collections covers this build. From the project root, including an unpacked source archive, run

```sh
(cd paper/v7 && sha256sum -c SHA256SUMS)
bash reproduce/run papers
```

The [script](../reproduce/papers) assembles a copy under `runs/paper/v7.*/manuscript/`. It uses the [official APT download](https://www.appliedprobability.org/author-information) and [checks](../reproduce/apt.py) the ZIP, `apt.cls` (v22) and `APT.bst` before compiling. No project environment, author directory or research dataset is needed. Checks cover the source, final log, 25 bibliography entries, extracted layout text and all 42 pages at 1,152 pixels on the long edge. PDF construction times can differ. Fonts, TeX and Poppler versions can affect rendering. Inspect `build.log`, `main.log` and the paired PNGs on a mismatch.

For an offline build, download the [official ZIP](https://drive.google.com/file/d/1RVzji6AdDbUVwm3pEi8ZamCeye9p6N91/view) in advance. Set `APT_ZIP` to its absolute path, for example

```sh
export APT_ZIP="$HOME/Downloads/APT-templates.zip"
sha256sum "$APT_ZIP"
bash reproduce/run papers
```

The ZIP dated 29 July 2026 must hash to `3aec346dd67f099cbbbb92c6b37afb3c1e1c23faa0f5a9d456c6c25cbfa4c40a`. Keep that copy if the publisher updates the link. A failed download or changed ZIP stops the build. The reading copy and all numerical checks remain usable without it.

## What changed

1. The fixed-system results and joint weak-link limits originated in version 6. In the [model](v7/manuscript/sections/model.tex) an exact four-update example now distinguishes constant refresh interval from constant microstep. [Sections 3–6](v7/manuscript/sections/fixed.tex) give the three observations and their proofs.
2. [Section 7](v7/manuscript/sections/regular.tex) adds conditional kink and drift calculations. [Sections 8–9](v7/manuscript/sections/family.tex) retain the two-arm subtraction and the joint limit. The continuous boundary coefficient is attributed separately from the [atomic recursion proof](v7/manuscript/sections/outer.tex).
3. [Section 10](v7/manuscript/sections/finite.tex) adds discrete predictions, a contrasting small-input limit and deterministic bounds. [Section 11](v7/manuscript/sections/validation.tex) reports two forecast rounds. The minor corrections clarify the opening comparisons, 33 distinct settings, the retrospective budget, [integration errors](v7/manuscript/appendices/simulation.tex) and the [AI note](v7/manuscript/sections/ai-note.tex). The numerical record ends at `a51ee47`.

See the [research guide](../RESEARCH.md) for the errors that motivated these changes. No later model-training studies enter the claims here.
