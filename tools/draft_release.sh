#!/usr/bin/env bash
# Creates or updates the draft of the next release: all pull requests since the last one, grouped by .github/release.yml.
# Only pages.yml runs it, after publishing. Nobody but the maintainers sees the draft, and it never publishes anything. Publishing it by hand updates the game.
# The first version is v1.0.0, then the middle number goes up. A tag or title changed in the draft is kept, the text is written anew.
# Usage: GH_TOKEN=... GITHUB_REPOSITORY=owner/name GITHUB_SHA=commit tools/draft_release.sh
set -euo pipefail
api="repos/$GITHUB_REPOSITORY"

last=$(gh api "$api/releases?per_page=100" --jq '[.[] | select((.draft or .prerelease) | not)][0].tag_name // ""')
read -r id tag < <(gh api "$api/releases?per_page=100" --jq '[.[] | select(.draft)][0] | if . then "\(.id) \(.tag_name)" else "" end') || true

if [ -n "$last" ] && [ "$(gh api "$api/compare/$last...$GITHUB_SHA" --jq .ahead_by)" = 0 ]; then
  echo "nothing new since $last"; exit 0
fi
if [ -z "${tag:-}" ]; then
  if [ -z "$last" ]; then tag=v1.0.0
  elif [[ $last =~ ^v([0-9]+)\.([0-9]+)\.[0-9]+$ ]]; then tag="v${BASH_REMATCH[1]}.$((BASH_REMATCH[2] + 1)).0"
  else echo "cannot count on from the tag '$last'" >&2; exit 1; fi
fi

notes=(-f "tag_name=$tag" -f "target_commitish=$GITHUB_SHA")
[ -z "$last" ] || notes+=(-f "previous_tag_name=$last")
body=$(gh api "$api/releases/generate-notes" "${notes[@]}" --jq .body)

if [ -n "${id:-}" ]; then
  gh api -X PATCH "$api/releases/$id" -f "tag_name=$tag" -f "target_commitish=$GITHUB_SHA" -f "body=$body" --silent
else
  gh api "$api/releases" -F draft=true -f "tag_name=$tag" -f "name=$tag" -f "target_commitish=$GITHUB_SHA" -f "body=$body" --silent
fi
echo "draft of $tag is up to date"
