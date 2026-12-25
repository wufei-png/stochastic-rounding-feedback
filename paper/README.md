# The author manuscript

[Download the 48-page PDF](https://github.com/wufei-png/stochastic-rounding-feedback/releases/download/v1.1.2/Which-Errors-Reveal-State-Feedback-in-Stochastic-Rounding.pdf) · [Read here](v7/Which-Errors-Reveal-State-Feedback-in-Stochastic-Rounding.pdf) · [LaTeX](v7/manuscript/main.tex) · [Bibliography](v7/manuscript/references.bib) · [Figures](v7/manuscript/figures/README.md) · [Checksums](v7/SHA256SUMS)

**Fei Wu (Shanghai Jiao Tong University, China). *Which Errors Reveal State Feedback in Stochastic Rounding?* Author manuscript, version 7, release v1.1.2, 26 December 2026.** When v1.1.1 was released, the journal was reviewing the sixth manuscript and had yet to receive the 48-page revision. The typesetting and line numbers imply no editorial decision. See [data and rights](../evidence/data.md#scope-of-the-release) and the [AI note](v7/manuscript/sections/ai-note.tex).

## Identify the version

| Release | Reading copy | How it relates to the experiments |
|---|---|---|
| [v1.1.2](https://github.com/wufei-png/stochastic-rounding-feedback/releases/tag/v1.1.2) | [48 pages](v7/Which-Errors-Reveal-State-Feedback-in-Stochastic-Rounding.pdf), 609,251 bytes | Fei Wu, Shanghai Jiao Tong University, China. The acknowledgements on p. 47 describe the group’s contributions. The ORCID and email remain on p. 1. |
| [25 December interim copy](https://github.com/wufei-png/stochastic-rounding-feedback/commit/5c625256d10554ae84297872101c937dfaae27be) | [48 pages](https://github.com/wufei-png/stochastic-rounding-feedback/blob/5c625256d10554ae84297872101c937dfaae27be/paper/v7/Which-Errors-Reveal-State-Feedback-in-Stochastic-Rounding.pdf), 609,001 bytes | The independent-researcher attribution omitted the group’s support and was superseded on 26 December. This copy remains available in the Git history and [Zenodo v1.1.1](https://doi.org/10.5281/zenodo.25576119). |
| [v1.1.1](https://github.com/wufei-png/stochastic-rounding-feedback/releases/tag/v1.1.1) | [48 pages](https://github.com/wufei-png/stochastic-rounding-feedback/releases/download/v1.1.1/Rounding-Visibility-v7.pdf), 608,906 bytes | Revised English, abstract and pagination. The three figures, four tables and scientific conclusions carry over. The abstract uses Figure 2(a) at 65,536 fresh steps. |
| [v1.1.0](https://github.com/wufei-png/stochastic-rounding-feedback/releases/tag/v1.1.0) | [45 pages](https://github.com/wufei-png/stochastic-rounding-feedback/releases/download/v1.1.0/Rounding-Visibility-v7.pdf), 595,791 bytes | The opening example follows the same paths through two final reads. The figures connect geometry, the finite-mesh shortfall and the second validation round. Section 12 returns to the cost of reuse. |
| [v1.0.0](https://github.com/wufei-png/stochastic-rounding-feedback/releases/tag/v1.0.0) | [42 pages, earlier version 7](https://github.com/wufei-png/stochastic-rounding-feedback/blob/v1.0.0/paper/v7/rounding-visibility-revision-7-minor.pdf) | The signed numerical record, including unsuccessful forecasts, is unchanged. Its [Figure 1](../evidence/validation-v1.0.0.pdf) uses the data now shown in Figure 3. |

The v1.1.0 and v1.1.1 attachments retain their original shared filename. The **frozen v1.1.1** file `Rounding-Visibility-v7.pdf` has SHA-256 `b2f139f68603a36dff0dc145ae6c769a289ae85c7a2a54cd4b31a99919aaa6e7`. The **v1.1.2 release** `Which-Errors-Reveal-State-Feedback-in-Stochastic-Rounding.pdf` has SHA-256 `faac6558b4e53caecb7843bf6ccdc56889651ec354f3aafd14c1dac089c35018`. [SHA256SUMS](v7/SHA256SUMS) covers that PDF and the 25 author files, including the three vector PDFs, the drawing script, instructions and empty directory markers. [ORIGINAL.sha256](v7/ORIGINAL.sha256) adds the hashes of the two APT files needed for a complete build.

For v1.1.2, build from the signed tag or download [paper-source-v7.tar.gz](https://github.com/wufei-png/stochastic-rounding-feedback/releases/download/v1.1.2/paper-source-v7.tar.gz). Extract it, enter `paper-source-v7/` and run the commands below. For the experimental record and redraw use the full Git history.

## Build and check the paper alone

Use Linux, Python 3.10+ (standard library), GNU coreutils, TeX Live with pdfLaTeX, BibTeX, latexmk and mathematics packages, and Poppler `pdfinfo`, `pdftotext` and `pdftoppm`. An installation of TeX Live with the recommended and extra LaTeX packages, science and extra fonts collections covers this build. From the project root, including an unpacked source archive, run

```sh
(cd paper/v7 && sha256sum -c SHA256SUMS)
bash reproduce/papers
```

The [script](../reproduce/papers) assembles a copy under `runs/paper/v7.*/manuscript/`. It uses the [official APT download](https://www.appliedprobability.org/author-information) and [checks](../reproduce/apt.py) the ZIP, `apt.cls` (v22) and `APT.bst` before compiling. No project environment, author directory or research dataset is needed. Checks cover the source, final log, 25 bibliography entries, extracted layout text, figure and table locations and all 48 pages at 1,152 pixels on the long edge. PDF construction times can differ. Fonts, TeX and Poppler versions can affect rendering. Inspect `build.log`, `main.log` and the paired PNGs on a mismatch.

For an offline build, download the [official ZIP](https://drive.google.com/file/d/1RVzji6AdDbUVwm3pEi8ZamCeye9p6N91/view) in advance. Set `APT_ZIP` to its absolute path, for example

```sh
export APT_ZIP="$HOME/Downloads/APT-templates.zip"
sha256sum "$APT_ZIP"
bash reproduce/papers
```

The ZIP dated 29 July 2026 must hash to `3aec346dd67f099cbbbb92c6b37afb3c1e1c23faa0f5a9d456c6c25cbfa4c40a`. Keep that copy if the publisher updates the link. A failed download or changed ZIP stops the build. The reading copy and all numerical checks remain usable without it.

## Redraw or check the numbers

The [figure guide](v7/manuscript/figures/README.md) gives the input columns, scalings and uncertainty conventions. The signed [v1.0.0 guide](https://github.com/wufei-png/stochastic-rounding-feedback/blob/v1.0.0/reproduce/README.md) linked on p. 47 documents the original simulation and scoring. Use the [current instructions](../reproduce/README.md) to match the pagination and figures here.

From a full clone, use the following commands. The first recalculates the numerical entries of Tables 1–4 and checks them against the TeX. The last uses the v1.0.0 Git objects, writes to a fresh directory in `runs/` and compares each new PDF with its published counterpart.

```bash
bash reproduce/run tables | cmp - evidence/numbers.txt
uv sync --frozen --python 3.11.14
bash reproduce/run paper-figures
```

The GitHub source archive suffices for the tables and the build. The standalone `paper-source-v7.tar.gz` attachment contains the paper and its build tools. Neither archive contains Git history. For redrawing, use a complete clone or the [three-tag Git bundle](../reproduce/README.md#replaying-offline). The [figure and table index](../evidence/index.md#figures-and-tables) maps the seven items to their pages and data.
