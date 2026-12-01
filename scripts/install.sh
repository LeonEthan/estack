#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
SKILLS_DIR="$REPO_ROOT/skills"

DRY_RUN=0
EXPLICIT_TARGETS=()

while [ "$#" -gt 0 ]; do
  case "$1" in
    --dry-run|-n)
      DRY_RUN=1
      shift
      ;;
    -h|--help)
      cat <<'EOF'
Usage: ./scripts/install.sh [--dry-run] [target_dir ...]

Symlinks every skill in ./skills into your agent harnesses' skill directories.
Without explicit target_dir arguments, syncs into:
  - ~/.claude/skills          (Claude Code, always)
  - ~/.agents/skills          (Agent Skills standard, always)
  - ~/.codex/skills           (Codex CLI, when ~/.codex exists)
  - ~/.config/opencode/skills (OpenCode, when ~/.config/opencode exists)
  - ~/.pi/agent/skills        (Pi, when ~/.pi/agent exists)
  - ~/.gemini/config/skills   (Antigravity, when ~/.gemini/config exists)
EOF
      exit 0
      ;;
    *)
      EXPLICIT_TARGETS+=("$1")
      shift
      ;;
  esac
done

TARGETS=()
if [ "${#EXPLICIT_TARGETS[@]}" -gt 0 ]; then
  TARGETS=("${EXPLICIT_TARGETS[@]}")
else
  TARGETS=("$HOME/.claude/skills" "$HOME/.agents/skills")
  [ -d "$HOME/.codex" ] && TARGETS+=("$HOME/.codex/skills")
  [ -d "$HOME/.config/opencode" ] && TARGETS+=("$HOME/.config/opencode/skills")
  [ -d "$HOME/.pi/agent" ] && TARGETS+=("$HOME/.pi/agent/skills")
  [ -d "$HOME/.gemini/config" ] && TARGETS+=("$HOME/.gemini/config/skills")
fi

collisions=0

for target in "${TARGETS[@]}"; do
  if [ "$DRY_RUN" -eq 0 ]; then
    mkdir -p "$target"
  fi
  echo "Syncing estack skills -> $target$( [ "$DRY_RUN" -eq 1 ] && echo " (dry-run)" || true )"

  # Clean dangling symlinks that point into this repo only.
  if [ -d "$target" ]; then
    for entry in "$target"/*; do
      [ -L "$entry" ] || continue
      [ -e "$entry" ] && continue
      link_dest="$(readlink "$entry" || true)"
      case "$link_dest" in
        "$SKILLS_DIR"/*)
          [ "$DRY_RUN" -eq 0 ] && rm "$entry"
          echo "  removed stale link: $(basename "$entry")"
          ;;
      esac
    done
  fi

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

    [ "$DRY_RUN" -eq 0 ] && ln -sfn "$src" "$dest"
    echo "  linked: $name"
  done
done

if [ "$collisions" -gt 0 ]; then
  echo "Done with $collisions conflict(s). Resolve them manually and re-run." >&2
  exit 1
fi

echo "Done."
