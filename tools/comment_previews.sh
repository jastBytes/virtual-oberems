#!/usr/bin/env bash
# Puts the link to its preview under each pull request, one comment that is changed with every push.
# Only pages.yml runs it, after publishing, with the output of tools/build_site.sh on standard input.
# Usage: GH_TOKEN=... GITHUB_REPOSITORY=owner/name tools/comment_previews.sh https://address/of/the/page/ < previews
set -euo pipefail
api="repos/$GITHUB_REPOSITORY"; page=${1%/}; mark='<!-- preview -->'

while read -r n sha; do
  [ -n "$n" ] || continue
  body="$mark
**[▶ Play the preview]($page/pr/$n/)** of $sha

It keeps its own save, apart from the published game, and goes away when the pull request is closed. The tests may still be running."
  id=$(gh api --paginate "$api/issues/$n/comments?per_page=100" --jq ".[] | select(.user.login == \"github-actions[bot]\" and (.body | startswith(\"$mark\"))) | .id" < /dev/null | sed -n 1p)
  if [ -z "$id" ]; then gh api "$api/issues/$n/comments" -f "body=$body" --silent < /dev/null
  elif [ "$(gh api "$api/issues/comments/$id" --jq .body < /dev/null)" != "$body" ]; then gh api -X PATCH "$api/issues/comments/$id" -f "body=$body" --silent < /dev/null
  fi
  echo "$n: $page/pr/$n/"
done
