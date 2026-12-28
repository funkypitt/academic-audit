# Academic Audit

Drop a scientific paper and its files (supplements, appendices, data) and read, in plain words, what does not add up.
It reports anomalies worth checking. It never proves fraud.

- `academic_audit.py`: the window (PyQt5), first start included; `words.py`: its sentences in six languages.
- `engine.py`: installs the engine in the app's own folder, talks to Claude Code or Antigravity through the user's
  subscription (API keys are removed from the environment), builds the case and the report.
- `raw_data.py`: checks of whole data files, without AI (xls, xlsx, csv, tsv, sav, dta).
- `packaging/toolkit.patch`: our corrections to the review engine.

Run: `python3 academic_audit.py`. Test: `ACADEMIC_AUDIT_ENGINE=/path/to/engine/python python3 tests/test_window.py`.

The review engine is the [Forensic Metascience AI Toolkit](https://github.com/The-Metascience-Observatory/forensic-metascience-ai-toolkit)
of The Metascience Observatory (2026), modified. It is downloaded separately under its own licence: non-commercial use,
at most 500 papers without permission, citation required. The licence of this repository covers our code only.
