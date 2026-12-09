#!/usr/bin/env bash
# Jarvis 满分工程 Phase 4 testshard 线：一键跑全量 pytest 分片。
# 用法（在仓库根执行）：
#   scripts/testshards/run_all.sh            # 跑全部未完成分片（断点续跑）
#   scripts/testshards/run_all.sh S1 S3     # 只跑指定分片
#   scripts/testshards/run_all.sh --force    # 全部重跑（含已 PASS 的分片）
# 约定：
#   - 测试 venv：$TESTSHARD_VENV（默认 /home/hatch/.venv-c1613-test/bin/python）
#   - TMPDIR=/tmp（512M tmpfs；跑前查空余）
#   - pytest tmp 根用 --basetemp 指到 $TESTSHARD_BASETEMP（默认
#     /dev/shm/testshard-pytest，800M tmpfs）：S3 实测网关导出测试单会话写
#     144M+ 大库，/tmp 512M 会满；磁盘 basetemp 实测慢约 3 倍（5.5 测/分钟
#     vs tmpfs 约 16 测/分钟，SQLite 隔离库走磁盘）；/dev/shm 空闲 800M、
#     本线独占。/tmp/pytest-of-root 为多线共享，rm /tmp/pytest-* 会误删他线
#     在途会话，故只清自己的 basetemp。
#   - 每片独立进程：pytest -q -p no:cacheprovider -n 2（xdist 两 worker）
#   - 每片跑完核：git status 干净、无 plugins/registry_index.json 残留；
#     脏树即停链（2026-12-09 S7 教训：仅告警会让后续分片在脏树上继续跑，
#     `configs/mcp/servers.json` 被写穿后 S8/S9 全在脏树上跑完）。
#     停链后先修污染源再续跑（已 FAIL 的分片会自动重跑）。
#   - 例外：tests/test_upgrade_api.py::test_member_status_hides_local_paths_but_admin_sees_diagnostics
#     对 basetemp 路径敏感——/dev/shm 下回包路径不命中其泄漏正则（无 /dev/shm/），
#     /tmp 下通过；该测试须单跑 --basetemp=/tmp/…（见 NOTES §4），不改测试本身。
#   - 状态文件：$TESTSHARD_LOG_DIR/status.tsv（PASS/EXPECTED/FAIL）；已 PASS/EXPECTED 的
#     分片默认跳过，主机重启后重跑即断点续跑。
#   - S0 为 PIL 采集中断 3 文件：预期 exit 2 + ModuleNotFoundError: No module
#     named 'PIL'（既存失败 #1：PIL 未声明），记 EXPECTED，不算绿。
set -u
REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SHARD_DIR="$REPO_ROOT/scripts/testshards/shards"
VENV_PY="${TESTSHARD_VENV:-/home/hatch/.venv-c1613-test/bin/python}"
LOG_DIR="${TESTSHARD_LOG_DIR:-$HOME/workspace/recovery/upgrade3-evidence/closing/rebuild/testshard-logs}"
BASETEMP="${TESTSHARD_BASETEMP:-/dev/shm/testshard-pytest}"
STATUS="$LOG_DIR/status.tsv"
mkdir -p "$LOG_DIR"
touch "$STATUS"

FORCE=0
WANT=()
for a in "$@"; do
  case "$a" in
    --force) FORCE=1 ;;
    S*) WANT+=("$a") ;;
    *) echo "未知参数: $a" >&2; exit 2 ;;
  esac
done
if [ "${#WANT[@]}" -eq 0 ]; then
  WANT=(S0 S1 S2 S3 S4 S5 S6 S7 S8 S9)
fi

status_of() { # $1=shard -> PASS|EXPECTED|FAIL|""（取最后一条）
  awk -F'\t' -v s="$1" '$1==s {r=$2} END {print r}' "$STATUS"
}

for SHARD in "${WANT[@]}"; do
  LIST="$SHARD_DIR/$SHARD.txt"
  [ -f "$LIST" ] || { echo "[$SHARD] 缺分片清单 $LIST" >&2; continue; }
  CUR="$(status_of "$SHARD")"
  if [ "$FORCE" -eq 0 ] && { [ "$CUR" = "PASS" ] || [ "$CUR" = "EXPECTED" ]; }; then
    echo "[$SHARD] 跳过（已有 $CUR，--force 可重跑）"
    continue
  fi
  echo "[$SHARD] 开始 $(date -u +%FT%TZ) 空余 /tmp: $(df -h /tmp | awk 'NR==2{print $4}')"
  # 只清自己的 basetemp（/tmp/pytest-of-root 多线共享，绝不 rm）
  rm -rf "$BASETEMP" 2>/dev/null || true
  mkdir -p "$BASETEMP"
  cd "$REPO_ROOT" || exit 1
  LOG="$LOG_DIR/shard-$SHARD.log"
  # shellcheck disable=SC2046
  TMPDIR=/tmp "$VENV_PY" -m pytest $(tr '\n' ' ' < "$LIST") \
    -q -p no:cacheprovider -n 2 --basetemp="$BASETEMP" >"$LOG" 2>&1
  RC=$?
  TAIL="$(tail -n 5 "$LOG" | tr '\n' ' | ')"
  # 隔离核查：工作树干净 + 无 registry_index.json 残留
  # 隔离核查只看跟踪文件改动与非本线新增文件（本线 scripts/testshards/ 未提交前为 ??，排除）
  DIRTY="$(git status --short | grep -v '^?? scripts/testshards/' | head -5)"
  REG="absent"
  [ -e "$REPO_ROOT/plugins/registry_index.json" ] && REG="PRESENT!"
  RESULT="FAIL"
  if [ "$SHARD" = "S0" ]; then
    # xdist 下采集中断 exit 1，单进程 exit 2；两者均接受
    if { [ "$RC" -eq 1 ] || [ "$RC" -eq 2 ]; } && grep -q "No module named 'PIL'" "$LOG"; then RESULT="EXPECTED"; fi
  elif [ "$RC" -eq 0 ]; then RESULT="PASS"; fi
  printf '%s\t%s\t%s\t%s\t%s\n' "$SHARD" "$RESULT" "$RC" "$(date -u +%FT%TZ)" "$TAIL" >>"$STATUS"
  echo "[$SHARD] $RESULT (exit $RC) registry_index.json=$REG"
  if [ -n "$DIRTY" ] || [ "$REG" = "PRESENT!" ]; then
    echo "[$SHARD] 停链：工作树被测试污染（或 registry_index.json 残留），后续分片不再跑："
    [ -n "$DIRTY" ] && echo "$DIRTY"
    [ "$REG" = "PRESENT!" ] && echo "plugins/registry_index.json PRESENT!"
    echo "[$SHARD] 尾行: $TAIL"
    echo "先修污染源（测试须把副作用写进 tmp，勿写跟踪文件），再重跑 run_all.sh 续跑。"
    exit 1
  fi
  echo "[$SHARD] 尾行: $TAIL"
done
echo "完成。状态见 $STATUS"
