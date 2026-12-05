#!/bin/sh
# Downloads the official Tor Browser APKs and refuses any file that does not
# match both the Tor Project's signature and the checksum of the tested release.
set -eu
VERSION=16.0.3
KEY=EF6E286DDA85EA2A4BA7DE684E2C6E8793298290
SHA256_x86_64=392b0fe0a761ccec934e3a3e7311b0da7afad5f1375cb2b32e258d790c603a62
SHA256_arm64=1838fa64a4f4e64a1efab2e242f13d1fe949d14890bb9cb0efeeac7f66e6d4aa

DEST="$(cd "$(dirname "$0")" && pwd)/tor/apk"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
export GNUPGHOME="$TMP/gnupg"
mkdir -m 700 "$GNUPGHOME"
mkdir -p "$DEST"

gpg --batch --quiet --auto-key-locate nodefault,wkd --locate-keys torbrowser@torproject.org >/dev/null

fetch() { # $1 = file name
    curl -fsSL -o "$TMP/$1" "https://dist.torproject.org/torbrowser/$VERSION/$1" ||
    curl -fsSL -o "$TMP/$1" "https://archive.torproject.org/tor-package-archive/torbrowser/$VERSION/$1"
}

for pair in x86_64:x86_64:$SHA256_x86_64 arm64:aarch64:$SHA256_arm64; do
    name=${pair%%:*}; rest=${pair#*:}; arch=${rest%%:*}; sum=${rest#*:}
    apk="tor-browser-android-$arch-$VERSION.apk"
    echo "Downloading $apk"
    fetch "$apk"
    fetch "$apk.asc"
    gpg --batch --status-fd 1 --verify "$TMP/$apk.asc" "$TMP/$apk" 2>/dev/null |
        grep -q "^\[GNUPG:\] VALIDSIG .* $KEY\$" || { echo "Bad signature: $apk" >&2; exit 1; }
    echo "$sum  $TMP/$apk" | sha256sum -c --quiet - || { echo "Bad checksum: $apk" >&2; exit 1; }
    mv "$TMP/$apk" "$DEST/TorBrowser-$name.apk"
done
echo "Tor Browser $VERSION verified and ready."
