#!/bin/sh
# Start KhudTaxBharo on Linux, or on a Mac through "Start KhudTaxBharo.command".
# The first start sets everything up inside this folder. Your returns stay in its "data" folder.
cd "$(dirname "$0")" || exit 1

new_enough() { "$1" -c 'import sys; sys.exit(sys.version_info < (3, 12))' >/dev/null 2>&1; }

for name in python3.14 python3.13 python3.12 python3 python; do
  found=$(command -v "$name" 2>/dev/null) || continue
  # On a Mac this one is only a stand-in that offers to install developer tools.
  [ "$(uname)" = Darwin ] && [ "$found" = /usr/bin/python3 ] && continue
  if new_enough "$found"; then exec "$found" tools/bootstrap.py "$@"; fi
done
# Double-clicking on a Mac does not always look in these places.
if [ -z "$KHUDTAXBHARO_ONLY_PATH" ]; then
  for found in /opt/homebrew/bin/python3 /usr/local/bin/python3 /Library/Frameworks/Python.framework/Versions/3.1[2-9]/bin/python3; do
    if [ -x "$found" ] && new_enough "$found"; then exec "$found" tools/bootstrap.py "$@"; fi
  done
fi

echo "KhudTaxBharo needs Python 3.12 or newer, and none was found on this computer." >&2
if [ "$(uname)" = Darwin ]; then
  echo "Get it from https://www.python.org/downloads/ and open KhudTaxBharo again." >&2
else
  echo "Install it with your system's software tool (on Ubuntu or Debian: sudo apt install python3 python3-venv) and start KhudTaxBharo again." >&2
fi
if [ -t 0 ]; then printf 'Press Enter to close. ' >&2; read -r _; fi
exit 1
