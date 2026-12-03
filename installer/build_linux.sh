#!/usr/bin/env bash
# Build the Linux installer: dist/CaseTwenty-<version>.deb
#   bash installer/build_linux.sh 1.0.0
# Needs: Python 3.12 (3.10+), Node.js 22, dpkg-deb. Run on Linux (PyInstaller can't cross-compile).
set -euo pipefail
VERSION="${1:-0.0.0}"
cd "$(dirname "$0")/.."
PY="${PYTHON:-python3}"

echo "==> 1/4 Building the page (nuxt generate)"
(cd frontend && npm ci && npm run generate)

echo "==> 2/4 Bundling Python + the game (PyInstaller)"
"$PY" -m pip install --quiet -r requirements.txt pyinstaller
rm -rf build/pyinstaller build/work
"$PY" -m PyInstaller --noconfirm --clean --distpath build/pyinstaller --workpath build/work installer/case_twenty.spec

echo "==> 3/4 Checking the bundle holds no secrets"
if grep -rIl --exclude-dir=web -E "sk-[A-Za-z0-9_-]{20,}" build/pyinstaller/CaseTwenty >/dev/null 2>&1; then
  echo "Found something that looks like an OpenAI key in the bundle. Stopping." >&2; exit 1
fi
if find build/pyinstaller/CaseTwenty \( -name ".env" -o -name "settings.json" -o -name "*.db" \) | grep -q .; then
  echo "Found a .env, settings.json or database in the bundle. Stopping." >&2; exit 1
fi

echo "==> 4/4 Making the .deb package"
PKG="build/deb/case-twenty"
rm -rf "$PKG"
mkdir -p "$PKG/DEBIAN" "$PKG/opt/case-twenty" "$PKG/usr/bin" "$PKG/usr/share/applications" \
         "$PKG/usr/share/icons/hicolor/256x256/apps"
cp -r build/pyinstaller/CaseTwenty/. "$PKG/opt/case-twenty/"
ln -s /opt/case-twenty/CaseTwenty "$PKG/usr/bin/case-twenty"
cp installer/linux/case-twenty.desktop "$PKG/usr/share/applications/"
cp installer/assets/icon-256.png "$PKG/usr/share/icons/hicolor/256x256/apps/case-twenty.png"
SIZE_KB=$(du -sk "$PKG" | cut -f1)
sed -e "s/@VERSION@/$VERSION/" -e "s/@SIZE@/$SIZE_KB/" installer/linux/control > "$PKG/DEBIAN/control"
install -m 755 installer/linux/postinst installer/linux/postrm "$PKG/DEBIAN/"
mkdir -p dist
dpkg-deb --root-owner-group --build "$PKG" "dist/CaseTwenty-$VERSION.deb"
echo "Done: dist/CaseTwenty-$VERSION.deb"
