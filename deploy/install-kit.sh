#!/bin/bash
# Link (or copy) the od-webui-kit into a home directory. Safe to run repeatedly.
#
#   od-install-kit [HOME] [--copy]
#
# Default: symlink ~/od and each ~/.agents/skills/od-* to /opt/od-webui-kit, so
# an image update refreshes every student at the next start and students cannot
# accidentally edit the shared templates. --copy makes private copies instead
# (use when the kit is not baked into the image, e.g. from a setup script).
set -euo pipefail

KIT="${OD_KIT_DIR:-/opt/od-webui-kit}"
TARGET="${1:-$HOME}"
MODE="link"
[ "${2:-}" = "--copy" ] && MODE="copy"

if [ ! -d "$KIT/od" ] || [ ! -d "$KIT/.agents/skills" ]; then
    echo "od-install-kit: kit not found at $KIT" >&2
    exit 1
fi

mkdir -p "$TARGET/.agents/skills" "$TARGET/projects"

place() {  # place SRC DST
    local src="$1" dst="$2"
    if [ -L "$dst" ] || [ -e "$dst" ]; then
        # Only replace what we own: an earlier link into the kit, or a copy we made.
        if [ -L "$dst" ] || [ -f "$dst/.od-webui-kit" ]; then
            rm -rf "$dst"
        else
            echo "od-install-kit: leaving existing $dst untouched" >&2
            return 0
        fi
    fi
    if [ "$MODE" = "link" ]; then
        ln -s "$src" "$dst"
    else
        cp -R "$src" "$dst"
        touch "$dst/.od-webui-kit"
    fi
}

place "$KIT/od" "$TARGET/od"
# ~/AGENTS.md is injected by Open WebUI into every chat on this terminal.
# Only create it; never overwrite a file the student or teacher wrote.
if [ -f "$KIT/od/AGENTS.md" ] && [ ! -e "$TARGET/AGENTS.md" ] && [ ! -L "$TARGET/AGENTS.md" ]; then
    ln -s "od/AGENTS.md" "$TARGET/AGENTS.md"
fi
# Remove links to skills that were dropped from the kit.
for link in "$TARGET/.agents/skills"/od-*; do
    [ -L "$link" ] && [ ! -e "$link" ] && rm -f "$link"
done
for skill in "$KIT/.agents/skills"/*/; do
    name="$(basename "$skill")"
    place "${skill%/}" "$TARGET/.agents/skills/$name"
done

echo "od-webui-kit installed into $TARGET ($MODE)"
