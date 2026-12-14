# IEEE conference paper (final, revised after peer review)

Four-page IEEE paper (`\documentclass[conference]{IEEEtran}`, IMRaD structure) built from the analysis outputs of this repository. The compiled PDF is [`KUSSAIN_ZHAKYP_IEEE_PAPER.pdf`](KUSSAIN_ZHAKYP_IEEE_PAPER.pdf). The changes made in response to the two peer reviews are listed point by point in [`RESPONSE_TO_REVIEWERS.md`](RESPONSE_TO_REVIEWERS.md).

## Files

```text
main.tex                      Preamble, title, abstract, keywords, \input of the sections, bibliography
sections/01_introduction.tex  Context, related evidence, gaps, RQ1-RQ3, contributions
sections/02_methodology.tex   Data, measures and samples; estimators, baselines and models; pipeline and benchmarks (Fig. 1)
sections/03_results.tex       Setup, RQ1-RQ3 results (Fig. 2, Tables I-II), discussion
sections/04_conclusion.tex    Threats to validity, conclusion, future work, data availability
references.bib                28 BibTeX entries checked against Crossref or the publisher page
make_assets.py                Writes generated/ from reports/*.json and data/processed/
generated/                    values.tex, paper_values.tex (number macros), fig_effects.pdf
RESPONSE_TO_REVIEWERS.md      Point-by-point response to reviewers 1 and 2
```

No number in the text is typed by hand: the sections use the macros in `generated/values.tex` (written by `src/build_report.py`) and `generated/paper_values.tex` (written by `make_assets.py` from `reports/results.json`, `reports/robustness.json` and `reports/benchmark_b10000.json`).

## Build

From the repository root:

```bash
python src/run_pipeline.py        # also runs src/robustness.py and paper/make_assets.py
cd paper && latexmk -pdf main.tex
cp main.pdf KUSSAIN_ZHAKYP_IEEE_PAPER.pdf
```

TeX Live needs the `IEEEtran`, `cite`, `booktabs`, `url` and `pgf/tikz` packages (all in a full TeX Live installation and on Overleaf).

## Overleaf

Upload the contents of `paper/` (including `generated/`) as a new project and compile `main.tex` with pdfLaTeX. Zotero users can import `references.bib` (File > Import) and keep the same citation keys with Better BibTeX.
