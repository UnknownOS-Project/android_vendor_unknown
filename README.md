# vendor/unknown

UnknownOS additions to the Android source tree.

## Tor Browser

`tor/` preinstalls the official, unmodified Tor Browser for Android. The APKs
are not stored here. Fetch and verify them before building (needs `curl` and `gpg`):

```sh
vendor/unknown/fetch-tor.sh
```

To update, change the version and checksums in `fetch-tor.sh` after verifying
the new release, and check the library list in `tor/Android.bp`.

UnknownOS is not affiliated with or endorsed by the Tor Project.
Tor Browser is distributed under its own licenses; see https://www.torproject.org/.

## Pixel 8 (shiba)

Proprietary files come from Google's own factory images, not from third parties:

```sh
cd device/google/shusky/shiba
# 1) the build the LineageOS tree pins a few files to (see proprietary-files.txt)
./extract-files.py <shiba-cp2a.260805.005-factory-*.zip>
# 2) the build the tree targets (CP3A.261005.005)
./extract-files.py <shiba-cp3a.261005.005-factory-*.zip>
```

Needs `lz4`, `python3-lxml`, `python3-yaml` and a `python` command. Verify the
zip checksums against https://developers.google.com/android/images first.
The firmware images (bootloader, radio) are packed into the zip exactly like
official LineageOS builds do; do not remove them (see Google's anti-rollback
notes for Pixel 8). The extracted files stay local; they are Google's and are
never published here.

## Sounds (`sounds/`)

UnknownOS's own notification, alarm, lock/unlock and battery sounds ("Terminal"
style) and ringtones ("Terminal + EDM", in `sounds/edm/`: Uplink, the default,
Overclock and Rainfall). They are synthesized from scratch by `sounds/generate.py`
with the helpers in `sounds/synth.py` (no samples or recordings); run
`python3 generate.py` in that folder to rebuild
the `.ogg` files (needs `ffmpeg` with libvorbis). `sounds.mk` installs them to
`/product/media/audio`; the defaults are set in `vendor/lineage`
(`ro.config.*` and the SettingsProvider overlay).
