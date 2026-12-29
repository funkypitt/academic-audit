First public version. Drop a scientific paper with its supplements and data files: every checking tool that applies runs
on them, each signal gets a second look, and a report says in plain words what does not add up.

**It finds anomalies worth checking. It never proves fraud, and a clean report does not prove that a paper is sound.**

| Your computer | File |
|---|---|
| Ubuntu 24.04 or newer, Debian 13, and relatives (x86-64) | `academic-audit_0.1.4_amd64.deb` |
| Mac with an Apple chip (M1 or newer), macOS 14 or newer | `academic-audit_0.1.4_macos_apple-silicon.dmg` |

**Linux:** `sudo apt install ./academic-audit_0.1.4_amd64.deb`

**Mac:** open the .dmg and drag Academic Audit to Applications. The app is not signed by Apple, so the first start is
refused: open System Settings › Privacy & Security, scroll down and click **Open Anyway**. Intel Macs are not supported.

The first start guides you, then downloads the checking engine: about 4.3 GB on disk, with 12 GB free while installing.

Tested by the build on a fresh Ubuntu and a fresh Mac: installation, engine, and every check that needs no assistant. Not
yet tested on a Mac: Claude, Gemini or your own model reading a paper. Reports are welcome.

The engine is for **non-commercial use**. See the [README](https://github.com/funkypitt/academic-audit#readme) for how far
to trust the results and for the licences.
