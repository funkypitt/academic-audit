#!/bin/bash
# Builds "Academic Audit.app" and its .dmg, on an Apple Silicon Mac with Python 3.12, PyQt5, PyInstaller, certifi and Rust.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"; cd "$HERE/.."
VERSION=$(sed -n 's/^VERSION = "\(.*\)"/\1/p' academic_audit.py); NAME="Academic Audit"; WORK="${TMPDIR:-/tmp}/aa-build"
rm -rf "$WORK" build dist out; mkdir -p "$WORK" out

# the scanners of Audit Science, compiled here from the commit the engine downloads
COMMIT=$(sed -n 's/^SCIENCE_COMMIT = "\(.*\)"/\1/p' engine.py)
curl -fsSL "https://codeload.github.com/marcusbuffett/science-audit/tar.gz/$COMMIT" | tar -xz -C "$WORK"
(cd "$WORK"/science-audit-* && RUSTFLAGS="--remap-path-prefix=$HOME=/build" cargo build --release -q -p science-audit-scanners)
BIN="$WORK/bin/darwin-$(uname -m)"; mkdir -p "$BIN"
cp "$WORK"/science-audit-*/target/release/science-audit-scanners "$BIN/"; strip "$BIN/science-audit-scanners"
codesign --force --sign - "$BIN/science-audit-scanners"

# the icon, drawn by Qt from the same SVG as on Linux
mkdir -p "$WORK/icon.iconset"
QT_QPA_PLATFORM=offscreen python - "$WORK/icon.iconset" <<'PY'
import sys
from PyQt5 import QtGui, QtSvg, QtWidgets
app = QtWidgets.QApplication([])
svg = QtSvg.QSvgRenderer("packaging/academic-audit.svg")
for s in (16, 32, 128, 256, 512):
    for k, end in ((1, ""), (2, "@2x")):
        im = QtGui.QImage(s * k, s * k, QtGui.QImage.Format_ARGB32)
        im.fill(0)
        p = QtGui.QPainter(im)
        svg.render(p)
        p.end()
        assert im.save(f"{sys.argv[1]}/icon_{s}x{s}{end}.png")
PY
iconutil -c icns "$WORK/icon.iconset" -o "$WORK/academic-audit.icns"

pyinstaller --noconfirm --windowed --name "$NAME" --icon "$WORK/academic-audit.icns" \
  --osx-bundle-identifier ch.gallaz.academicaudit --hidden-import certifi --collect-data certifi \
  --hidden-import PyQt5.QtSvg \
  --add-data "$PWD/raw_data.py:." --add-data "$PWD/prism.py:." --add-data "$PWD/adapters:adapters" \
  --add-data "$PWD/tests/sample.csv:tests" --add-data "$PWD/tests/sample.pdf:tests" \
  --add-data "$PWD/packaging/toolkit.patch:packaging" --add-data "$PWD/packaging/engine-versions-macos.txt:packaging" \
  --add-data "$PWD/packaging/whole_review.yaml:packaging" --add-data "$PWD/packaging/academic-audit.svg:packaging" \
  --add-data "$PWD/packaging/fonts:packaging/fonts" --add-data "$PWD/packaging/bin/LICENSE.science-audit:packaging/bin" \
  --add-data "$BIN:packaging/bin/$(basename "$BIN")" --specpath "$WORK" --workpath "$WORK/build" academic_audit.py
plutil -replace CFBundleShortVersionString -string "$VERSION" "dist/$NAME.app/Contents/Info.plist"
plutil -replace LSMinimumSystemVersion -string 14.0 "dist/$NAME.app/Contents/Info.plist"
plutil -replace NSHighResolutionCapable -bool true "dist/$NAME.app/Contents/Info.plist"
# Ad hoc signature: on Apple Silicon an unsigned program does not start at all.
codesign --force --deep --sign - "dist/$NAME.app"
codesign --verify --deep --strict "dist/$NAME.app"
mkdir "$WORK/dmg"; cp -R "dist/$NAME.app" "$WORK/dmg/"; ln -s /Applications "$WORK/dmg/Applications"
for try in 1 2 3; do
  hdiutil create -volname "$NAME" -srcfolder "$WORK/dmg" -ov -format UDZO "out/academic-audit_${VERSION}_macos_apple-silicon.dmg" && break
  [ $try = 3 ] && exit 1; sleep 15
done
ls -la out
