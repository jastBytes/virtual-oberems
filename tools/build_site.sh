#!/usr/bin/env bash
# Builds the whole published page: the latest release, the newest commit of main with green tests in preview/, and every open pull request that changes game/ in pr/<number>/.
# Every publish replaces the whole page, so each run builds all of it. Previews of closed pull requests go away by themselves.
# Only pages.yml runs it. Files of pull requests are copied, never run, and forks get no preview: it would share its address, and so the saves, with the game.
# Usage: GH_TOKEN=... GITHUB_REPOSITORY=owner/name tools/build_site.sh folder    needs all branches and tags (fetch-depth: 0), prints "number commit" of each pull request with a preview
set -euo pipefail
api="repos/$GITHUB_REPOSITORY"; out=$1; here=$(dirname "$0")

unpack() { mkdir -p "$2" && git archive "$1" game | tar -x -C "$2" --strip-components=1; } # commit, folder

# A preview keeps its own save, a half-finished version must not damage the real one. Before the stamp, which adds up the changed files
preview() { # folder, name of the save, commit
  local to="$out/$1"
  unpack "$3" "$to" && sed -i "s/'emsbachtal/'emsbachtal-$2/g" "$to"/*.js "$to/index.html" && python3 "$here/stamp.py" "$to" "$3"
}

tag=$(gh api "$api/releases/latest" --jq .tag_name) || { echo "no published release" >&2; exit 1; } # neither drafts nor pre-releases
release=$(git rev-parse --verify "refs/tags/$tag^{commit}")
unpack "$release" "$out"
python3 "$here/stamp.py" "$out" "$release" "$tag"
echo "release: $tag $release" >&2

main=$(gh api "$api/actions/workflows/test.yml/runs?branch=main&event=push&status=success&per_page=1" --jq '.workflow_runs[0].head_sha // ""')
[ -n "$main" ] || { echo "no commit of main with green tests" >&2; exit 1; }
preview preview preview "$main" >&2
echo "main: $main" >&2

pulls=$(gh api "$api/pulls?state=open&per_page=100" --jq ".[] | select(.head.repo.full_name == \"$GITHUB_REPOSITORY\") | \"\(.number) \(.head.sha)\"")
while read -r n sha; do
  [ -n "$n" ] || continue
  changed=$(git diff --name-only "origin/main...$sha" -- game) || changed=unknown # then preview fails too, and says so
  [ -n "$changed" ] || continue
  if preview "pr/$n" "pr$n" "$sha" >&2; then echo "$n $sha"
  else rm -rf "$out/pr/$n"; echo "::warning::no preview of pull request $n ($sha)" >&2; fi # one broken branch must not stop the game
done <<< "$pulls"
