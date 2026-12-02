#!/bin/bash
# Wrapper entrypoint: install the kit into the home directory, then hand over
# to the stock Open Terminal entrypoint unchanged.
set -e
/usr/local/bin/od-install-kit "$HOME" >/dev/null 2>&1 || echo "warning: od-webui-kit install failed" >&2
exec /app/entrypoint.sh "$@"
