#!/bin/bash
# UnknownOS never ships bootloader/radio firmware. extract-files.py writes the
# firmware images (abl, bl1, bl2, bl31, gcf, gsa, gsa_bl1, ldfw, modem, pbl, tzsw)
# into the OTA package; this removes them again. Run it after every
# `extract-files.py` of vendor/google/shiba. The phone keeps its stock firmware.
set -euo pipefail
v="${1:-$(cd "$(dirname "$0")/../../.." && pwd)/vendor/google/shiba}"
[ -d "$v" ] || { echo "missing $v" >&2; exit 1; }
python3 - "$v" <<'PY'
import re, sys, os
v = sys.argv[1]
p = os.path.join(v, "BoardConfigVendor.mk")
s = open(p).read()
s = re.sub(r"AB_OTA_PARTITIONS \+= \\\n(?:    \S+(?: \\)?\n?)+", "# UnknownOS: firmware partitions removed (strip-firmware.sh)\n", s)
open(p, "w").write(s)
p = os.path.join(v, "Android.mk")
s = open(p).read()
s = re.sub(r"\$\(call add-radio-file-sha1-checked,[^\n]*\n", "", s)
open(p, "w").write(s)
PY
rm -f "$v"/radio/*.img
grep -q "AB_OTA_PARTITIONS" "$v/BoardConfigVendor.mk" && { echo "firmware still listed" >&2; exit 1; }
grep -q "add-radio-file" "$v/Android.mk" && { echo "radio files still listed" >&2; exit 1; }
echo "OK: no firmware in $v"
