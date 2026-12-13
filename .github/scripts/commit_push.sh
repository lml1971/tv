#!/usr/bin/env bash
# 提交并推送 tv.txt / tv.m3u（A4 / B3 共用，避免两处重复脚本）
set -u
msg="${1:-chore: update tv.txt + tv.m3u}"
git config user.name  "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git add -f tv.txt
[ -f tv.m3u ] && git add -f tv.m3u
if git diff --cached --quiet; then
  echo "::notice::无变化，跳过提交"; exit 0
fi
git commit -m "${msg} [$(date -u +%Y-%m-%dT%H:%M:%SZ)]"
for i in 1 2 3; do
  if git pull --rebase origin "$GITHUB_REF_NAME" && git push origin "HEAD:$GITHUB_REF_NAME"; then
    echo "推送成功"; exit 0
  fi
  echo "推送失败，第 $i 次重试..."; sleep 3
done
echo "::error::推送失败（已重试 3 次）"; exit 1
