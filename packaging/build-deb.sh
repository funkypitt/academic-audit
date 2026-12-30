#!/bin/bash
# Builds academic-audit_<version>_amd64.deb next to this script. Needs dpkg-deb and fakeroot.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"; SRC="$HERE/.."; LIB=usr/lib/academic-audit
VERSION=$(grep -oE '^VERSION = "[^"]+"' "$SRC/academic_audit.py" | cut -d'"' -f2)
ROOT="$HERE/deb-root"; rm -rf "$ROOT"
for f in academic_audit.py engine.py fetch.py raw_data.py prism.py words.py biases.py tests/sample.csv tests/sample.pdf packaging/toolkit.patch packaging/engine-versions.txt packaging/whole_review.yaml \
         adapters/audit_science.py adapters/images.py adapters/panels.py adapters/paper_text.py adapters/read_pdf.py adapters/calculator.py adapters/title.py adapters/random_draws.py; do
  install -Dm644 "$SRC/$f" "$ROOT/$LIB/$f"
done
for f in "$HERE"/fonts/*; do install -Dm644 "$f" "$ROOT/$LIB/packaging/fonts/$(basename "$f")"; done
install -Dm755 "$HERE/bin/linux-x86_64/science-audit-scanners" "$ROOT/$LIB/packaging/bin/linux-x86_64/science-audit-scanners"
install -Dm755 /dev/stdin "$ROOT/usr/bin/academic-audit" <<'SH'
#!/bin/sh
exec python3 /usr/lib/academic-audit/academic_audit.py "$@"
SH
install -Dm644 "$HERE/academic-audit.desktop" "$ROOT/usr/share/applications/academic-audit.desktop"
install -Dm644 "$HERE/academic-audit.svg" "$ROOT/usr/share/icons/hicolor/scalable/apps/academic-audit.svg"
install -Dm644 "$SRC/LICENSE" "$ROOT/usr/share/doc/academic-audit/copyright"
install -Dm644 "$HERE/bin/LICENSE.science-audit" "$ROOT/usr/share/doc/academic-audit/LICENSE.science-audit"
mkdir -p "$ROOT/DEBIAN"
cat > "$ROOT/DEBIAN/control" <<CTRL
Package: academic-audit
Version: $VERSION
Section: science
Priority: optional
Architecture: amd64
Depends: python3 (>= 3.12), python3-pyqt5, python3-pyqt5.qtsvg, xdg-user-dirs, xdg-utils, bubblewrap
Maintainer: funkypitt <funkypitt@users.noreply.github.com>
Description: Check a scientific paper, its data and its figures
 Drop a paper with its supplements and data files; every public checking tool
 runs on them, each signal is looked at a second time, and the report says in
 plain words what does not add up. It finds anomalies, it never proves fraud.
 The checking engine is downloaded at the first start, under its own licence
 (non-commercial use).
CTRL
fakeroot dpkg-deb --build "$ROOT" "$HERE/academic-audit_${VERSION}_amd64.deb"
rm -rf "$ROOT"
