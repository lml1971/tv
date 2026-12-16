#!/usr/bin/env bash
# 提交并推送 tv.txt / tv.m3u（A4 / B3 共用，避免两处重复脚本）
set -u
msg="${1:-chore: update tv.txt + tv.m3u}"
branch="${GITHUB_REF_NAME:-}"

# 标签构建只发布 EXE，不应把标签名当作分支推送。
if [ "${GITHUB_REF_TYPE:-branch}" = "tag" ]; then
  echo "::notice::标签触发，跳过聚合产物推送"
  exit 0
fi
if [ -z "$branch" ]; then
  echo "::error::GITHUB_REF_NAME 为空，无法确定目标分支"
  exit 1
fi
if [ ! -s tv.txt ]; then
  echo "::error::tv.txt 不存在或为空，拒绝提交"
  exit 1
fi

git config user.name  "github-actions[bot]" || exit 1
git config user.email "41898282+github-actions[bot]@users.noreply.github.com" || exit 1
git add -f tv.txt || exit 1
if [ -f tv.m3u ]; then
  git add -f tv.m3u || exit 1
fi
if git diff --cached --quiet; then
  echo "::notice::无变化，跳过提交"
  exit 0
fi
git commit -m "${msg} [$(date -u +%Y-%m-%dT%H:%M:%SZ)]" || exit 1

abort_rebase() {
  git rebase --abort >/dev/null 2>&1 || true
}

sync_and_push() {
  # 不直接用 pull：先明确更新目标分支，再把本次自动产物 rebase 到其最新提交。
  if ! git fetch origin "$branch"; then
    return 1
  fi

  # 远端若也改了 tv.txt/tv.m3u，theirs 指当前正在回放的本次产物；
  # 远端对 sources.txt、设置等其它文件的修改仍完整保留。
  if ! git rebase -X theirs "origin/$branch"; then
    conflicted="$(git diff --name-only --diff-filter=U)"
    unexpected=0
    while IFS= read -r file; do
      [ -z "$file" ] && continue
      case "$file" in
        tv.txt|tv.m3u) ;;
        *) unexpected=1 ;;
      esac
    done <<< "$conflicted"

    if [ "$unexpected" -ne 0 ] || [ -z "$conflicted" ]; then
      echo "::error::rebase 出现非产物冲突：${conflicted:-未知}，已中止，未强行覆盖"
      abort_rebase
      return 2
    fi

    # 某些 Git 版本在 modify/delete 等场景不会完全服从 -X theirs，逐个文件兜底。
    while IFS= read -r file; do
      [ -z "$file" ] && continue
      echo "::notice::${file} 与远端冲突，保留本次已验证的生成产物"
      if ! git checkout --theirs -- "$file"; then
        abort_rebase
        return 2
      fi
      git add -f "$file"
    done <<< "$conflicted"
    if ! GIT_EDITOR=true git rebase --continue; then
      echo "::error::产物冲突处理后仍无法完成 rebase"
      abort_rebase
      return 2
    fi
  fi

  git push origin "HEAD:$branch"
}

for i in 1 2 3 4 5; do
  if sync_and_push; then
    echo "推送成功"
    exit 0
  else
    rc=$?
  fi
  if [ "$rc" -eq 2 ]; then
    exit 1
  fi
  echo "推送失败，第 $i 次重试..."
  [ "$i" -lt 5 ] && sleep 3
done
echo "::error::推送失败（已重试 5 次）"
exit 1
