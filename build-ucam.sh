#!/bin/bash
# Build U Cam with Gradle and copy the APK where the ROM build expects it.
# Usage: vendor/unknown/build-ucam.sh <UCam checkout> [debug|release]
# Needs ANDROID_HOME (platform android-37.0, build-tools 37.0.0) and JDK 21.
# The release type needs keystore.properties in the UCam checkout (never committed).
set -euo pipefail
src="${1:?path to UCam checkout}"
type="${2:-release}"
here="$(cd "$(dirname "$0")" && pwd)"
cd "$src"
case "$type" in
  debug)   ./gradlew --no-daemon assembleDebug;   apk=app/build/outputs/apk/debug/app-debug.apk ;;
  release) ./gradlew --no-daemon assembleRelease; apk=app/build/outputs/apk/release/app-release.apk ;;
  *) echo "type must be debug or release" >&2; exit 1 ;;
esac
install -D -m 644 "$apk" "$here/ucam/apk/UCam.apk"
echo "OK: $here/ucam/apk/UCam.apk"
