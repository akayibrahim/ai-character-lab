#!/bin/zsh
# Link the skills into the folders agent tools read:
#   ~/.claude/skills  (Claude Code, opencode)      ~/.agents/skills  (Codex, opencode)
# Existing entries with the same name are left alone.
HERE=${0:A:h}
for dest in "$HOME/.claude/skills" "$HOME/.agents/skills"; do
  mkdir -p "$dest"
  for s in "$HERE"/skills/*(/); do
    name=${s:t}
    if [[ -e "$dest/$name" || -L "$dest/$name" ]]; then echo "exists, skipped: $dest/$name"
    else ln -s "$s" "$dest/$name" && echo "linked: $dest/$name"; fi
  done
done
