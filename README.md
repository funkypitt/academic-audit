# Academic Audit

Drop a scientific paper with its supplements, appendices and data files. Every checking tool that applies runs on them,
each signal is looked at a second time, and a report says in plain words what does not add up.

**It finds anomalies worth checking. It never proves fraud, and a clean report does not prove that a paper is sound.**

![A report on the invented example](docs/report.png)

English, French, German, Spanish, Portuguese, Russian.

## What it checks

| | With |
|---|---|
| Data files, every row (xls, xlsx, csv, tsv, sav, dta, and GraphPad Prism: pzf, pzfx, prism): values spread too evenly, vanishing round numbers, copied blocks, rows that come back shuffled (in one table, between sheets or files), rows out of order, mixed fonts | our own checks, `raw_data.py` |
| Panels that look alike inside the figures, also mirrored, turned or stretched | our own comparison, `adapters/panels.py` |
| Identical pictures and copied areas | [Metascience Observatory image analysis](https://github.com/The-Metascience-Observatory/metascience-observatory-image-analysis) |
| Spreadsheets, figures and statistics | [Audit Science](https://github.com/marcusbuffett/science-audit) |
| Values produced by a seeded random generator | [rngdetect](https://github.com/The-Metascience-Observatory/metascience-observatory-rng-detector) |
| Printed p-values, recalculated | statcheck |
| The paper's text, tables and method | [Forensic Metascience AI Toolkit](https://github.com/The-Metascience-Observatory/forensic-metascience-ai-toolkit) |

The report lists what ran, what had nothing to check and what failed.

## From a DOI

Instead of dropping files, paste a DOI, a link or a PubMed number. The app looks in PubMed Central's open archive, on the
publisher's page, among the legal copies known to OpenAlex, and in the deposits the paper names (Zenodo, OSF, Figshare). It
lists what was found, refused or missing before anything starts, says when a paper has been retracted, and the report repeats
what could not be examined. It never goes around a paywall: what is closed, you download with your own access and drop in.

## Risks of bias, apart from the rest

For studies on people, a separate section asks 65 questions about bias, those that fit the design: what in this study
creates the risk, which way it pushes the result, and whether the authors say so. These are not errors, let alone fraud.
The [collection](docs/BIASES.md) covers the 83 entries of the Catalogue of Bias and the domains of RoB 2, ROBINS-I,
QUADAS-2, ROBIS, AMSTAR 2 and PROBAST, plus further points of method, each with its published reference. Biases that hide
an effect count as much as those that inflate one.

Quotes are searched for word for word in the paper. When the assistant says that the authors never mention a risk, the
program looks for the words itself and has the passages read again.

The questions never name a particular drug, and the result must not depend on which one is studied. A small test: three studies
were read twice as they are, then with the treatment's name masked, then with it swapped for another. The lists of risks
agreed at 0.88 to 0.96 between two plain readings, 0.88 to 0.98 masked and 0.83 to 0.98 swapped (1 is identical), with
Claude. The ranking from major to minor is less stable. Small models find much less.

## The assistant

Reading the paper and double-checking the signals needs one of these, chosen at the first start:

- a **Claude** subscription, through Claude Code. **Claude Sonnet is recommended** and chosen by default: every measurement
  below was made with it, and Opus did no better on our cases (biases in three studies, similar panels in eleven papers) for
  about twice the usage. Opus and Fable can be chosen;
- a **Google** account (Gemini), through Antigravity, with a choice among the account's models;
- **your own model**, on this computer or your private network (llama.cpp, LM Studio, Ollama). Nothing goes on the
  internet. The larger the model's context, the deeper the review: by parts, in one go from 96 000 tokens, complete from
  200 000. The two larger settings have not yet been proven on a full review;
- **none**: data and figures are still compared, on this computer only.

API keys found on the computer are never used. With Claude or Gemini the files are sent to Anthropic or Google: choose
your own model, or none, for a confidential manuscript or patient data.

## Install

Take the file for your computer from the [latest release](https://github.com/funkypitt/academic-audit/releases/latest).

- **Linux** (x86-64, Python 3.12 or newer: Ubuntu 24.04, Debian 13 and relatives):
  `sudo apt install ./academic-audit_*_amd64.deb`
- **Mac with an Apple chip, macOS 14 or newer:** open the .dmg and drag the app to Applications. It is not signed by Apple, so the first
  start is refused: open System Settings › Privacy & Security and click **Open Anyway**. Intel Macs are not supported.
  The checks are tested on a Mac by the build; reading a paper with an assistant is not yet.

The first start guides you and downloads the engine: about 4.3 GB on disk (12 GB free while installing). Windows is not
ready.

To build them yourself: `packaging/build-deb.sh` (needs `fakeroot`) and `packaging/build-dmg.sh` (on a Mac).

On Ubuntu 24.04 and newer, the system by default forbids the closed space in which the assistant runs its own
calculations. The review works without it, all other checks are unaffected, and the report says so ("Not installed").

## How far to trust it

Small measurements made while building it, not a validation study:

- data checks: an alert on 5 of 400 public teaching datasets not used for tuning;
- figures, from the PDF alone, on 34 papers retracted over images and 34 others: 7 and 4 flagged, 5 and 1 still standing
  after a blind second look by Claude. **Most papers with image problems are missed.** The filter had been adjusted on
  these same papers, so expect a little less.

Original figure files find more than the reduced pictures inside a PDF. Pictures are only compared within one case, not
with other publications. A resemblance can have a good reason. Read the evidence yourself, and ask the authors before
drawing conclusions in public.

## Licences

The code of this repository is under the MIT licence. The parts it uses keep their own:

- The **Forensic Metascience AI Toolkit** and the **image analysis** package (The Metascience Observatory, 2026) are
  downloaded at installation, not included. They are for **non-commercial use only**; the toolkit is limited to 500 papers
  without permission; published work that uses them must cite them. `packaging/toolkit.patch` is our change to the toolkit
  and follows the toolkit's licence.
- `packaging/bin` holds the scanners of Audit Science (MIT), compiled without changes.
- Roboto (`packaging/fonts`) is under the Apache License 2.0.

## Tests

```bash
python3 tests/test_local.py
ACADEMIC_AUDIT_ENGINE=~/.local/share/academic-audit/engine/venv/bin/python python3 tests/test_window.py
academic-audit --self-test -        # the engine and every check without an assistant, on an invented case
```
