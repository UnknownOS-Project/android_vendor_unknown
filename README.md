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
