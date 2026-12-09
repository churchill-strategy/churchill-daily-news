#!/usr/bin/env bash
# Push one morning's briefing to daily/<date>/<region>/ on main.
#   bash engine/publish.sh <date YYYY-MM-DD> <region folder> <render dir, e.g. engine/out/2026-12-10>
# Run from the repo root. Retries because the feed bot moves main every ~10 minutes.
# Exits 0 only when the folder is on origin/main. Prints PUBLISHED or PUBLISH FAILED as the last line.
set -u
date=$1 region=$2 src=$3
dest="daily/$date/$region"
mkdir -p "$dest"
(cd "$src" && find . -type f \( -name '*.jpg' -o -name '*.pdf' -o -name 'captions.md' -o -name 'contact-sheet.png' \) -print0 \
  | xargs -0 -I{} cp --parents {} "$OLDPWD/$dest/")
[ -n "$(ls -A "$dest")" ] || { echo "PUBLISH FAILED: nothing to copy from $src"; exit 1; }
git add "$dest"
if git diff --cached --quiet; then echo "PUBLISHED $dest (already on main, nothing new)"; exit 0; fi
git -c user.name="Churchill Strategy" -c user.email="winston.pon@churchillstrategy.ca" \
  commit -q -m "${region^} briefing $date"
mine=$(git rev-parse HEAD)
for i in 1 2 3 4 5 6; do
  git fetch -q --depth=50 origin main
  git rebase -q --onto origin/main "$mine~1" "$mine" 2>/dev/null || { git rebase --abort 2>/dev/null; sleep 5; continue; }
  if git -c push.negotiate=true push -q origin HEAD:main 2>&1; then
    git fetch -q --depth=1 origin main
    if git cat-file -e "origin/main:$dest/captions.md" 2>/dev/null; then echo "PUBLISHED $dest"; exit 0; fi
  fi
  mine=$(git rev-parse HEAD); sleep $((i * 10))
done
echo "PUBLISH FAILED: could not push $dest after 6 tries"; exit 1
