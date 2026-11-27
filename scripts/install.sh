#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
SKILLS_DIR="$REPO_ROOT/skills"

if [ "$#" -gt 0 ]; then
  TARGETS=("$@")
else
  TARGETS=("$HOME/.claude/skills" "$HOME/.agents/skills")
  if [ -d "$HOME/.gemini/config" ]; then
    TARGETS+=("$HOME/.gemini/config/skills")
  fi
fi

collisions=0

for target in "${TARGETS[@]}"; do
  mkdir -p "$target"
  echo "Syncing estack skills -> $target"

  # Clean dangling symlinks that point into this repo only.
  for entry in "$target"/*; do
    [ -L "$entry" ] || continue
    [ -e "$entry" ] && continue
    link_dest="$(readlink "$entry" || true)"
    case "$link_dest" in
      "$SKILLS_DIR"/*)
        rm "$entry"
        echo "  removed stale link: $(basename "$entry")"
        ;;
    esac
  done

  # Link every skill directory (all skills installed together to avoid broken cross-references).
  for src in "$SKILLS_DIR"/*; do
    [ -d "$src" ] && [ -f "$src/SKILL.md" ] || continue
    name="$(basename "$src")"
    dest="$target/$name"

    if [ -e "$dest" ] && [ ! -L "$dest" ]; then
      echo "  CONFLICT (real file/dir exists, skipped): $dest" >&2
      collisions=$((collisions + 1))
      continue
    fi

    if [ -L "$dest" ]; then
      existing="$(readlink "$dest" || true)"
      case "$existing" in
        "$SKILLS_DIR"/*) ;;
        *)
          echo "  CONFLICT (symlink owned elsewhere -> $existing, skipped): $dest" >&2
          collisions=$((collisions + 1))
          continue
          ;;
      esac
    fi

    ln -sfn "$src" "$dest"
    echo "  linked: $name"
  done
done

if [ "$collisions" -gt 0 ]; then
  echo "Done with $collisions conflict(s). Resolve them manually and re-run." >&2
  exit 1
fi

echo "Done."
