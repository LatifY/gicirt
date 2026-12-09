#!/bin/bash
set -euo pipefail

cd "$(dirname "$0")/.."

if [ "$(uname -m)" != "arm64" ]; then
    echo "Build this on an Apple Silicon Mac."
    exit 1
fi

PYTHON="${PYTHON:-python3}"
SIGN_IDENTITY="${SIGN_IDENTITY:-}"
NOTARY_PROFILE="${NOTARY_PROFILE:-}"
VERSION="$("$PYTHON" -c 'import gicirt; print(gicirt.__version__)')"
APP="dist/Gıcırt.app"
DMG="dist/Gicirt-$VERSION.dmg"
ENTITLEMENTS="assets/entitlements.plist"

if [ ! -d .build-venv ]; then
    "$PYTHON" -m venv .build-venv
fi
.build-venv/bin/pip install --quiet --upgrade pip
.build-venv/bin/pip install --quiet -r requirements.txt pyinstaller

rm -rf build dist
.build-venv/bin/pyinstaller --noconfirm --clean gicirt.spec
rm -rf dist/Gicirt

sign() {
    for attempt in 1 2 3 4 5; do
        if codesign --force --options runtime --timestamp --sign "$SIGN_IDENTITY" "$@"; then
            return 0
        fi
        sleep "$attempt"
    done
    echo "codesign failed: $*"
    return 1
}

if [ -n "$SIGN_IDENTITY" ]; then
    while IFS= read -r -d '' file; do
        if file "$file" | grep -q "Mach-O"; then
            sign "$file"
        fi
    done < <(find "$APP/Contents" -type f ! -path "$APP/Contents/MacOS/*" -print0)
    find "$APP/Contents" -type d -name "*.framework" -print0 | while IFS= read -r -d '' framework; do
        sign "$framework"
    done
    sign --entitlements "$ENTITLEMENTS" "$APP/Contents/MacOS/Gicirt"
    sign --entitlements "$ENTITLEMENTS" "$APP"
else
    codesign --force --deep --sign - "$APP"
fi
codesign --verify --deep --strict "$APP"

STAGE="$(mktemp -d)"
cp -R "$APP" "$STAGE/"
ln -s /Applications "$STAGE/Applications"
hdiutil create -quiet -volname "Gıcırt" -srcfolder "$STAGE" -ov -format UDZO "$DMG"
rm -rf "$STAGE"

if [ -n "$SIGN_IDENTITY" ]; then
    codesign --force --timestamp --sign "$SIGN_IDENTITY" "$DMG"
fi

if [ -n "$NOTARY_PROFILE" ]; then
    xcrun notarytool submit "$DMG" --keychain-profile "$NOTARY_PROFILE" --wait
    xcrun stapler staple "$DMG"
elif [ -n "${APPLE_ID:-}" ] && [ -n "${APPLE_TEAM_ID:-}" ] && [ -n "${APPLE_APP_PASSWORD:-}" ]; then
    xcrun notarytool submit "$DMG" --apple-id "$APPLE_ID" --team-id "$APPLE_TEAM_ID" \
        --password "$APPLE_APP_PASSWORD" --wait
    xcrun stapler staple "$DMG"
fi

echo
echo "App: $APP"
echo "DMG: $DMG"
