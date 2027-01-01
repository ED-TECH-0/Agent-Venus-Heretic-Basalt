#!/usr/bin/env bash
set -euo pipefail
model="$(dirname "$(realpath "$0")")/Agent-Venus-35BA3B-Heretic-max-STQ-2.5.basalt"
usage() {
 echo 'Usage: run-venus.sh [quality|fast|original|long|publisher] [mtp|baseline|dflash2]' >&2
 exit 2
}
profile=${VENUS_PROFILE:-quality}
case "${1:-}" in
 fast|quality|original|long|publisher) profile=$1; shift;;
esac
(( $# <= 1 )) || usage
case "${1:-auto}" in auto|baseline|mtp|dflash2) ;; *) usage;; esac
ctx=4096
reserve=512
vision=dynamic
kv=nvfp4
prefill=64
budget=4
spec=2
ram_flags=()
effort=low
temp=0
case "$profile" in
 fast|quality|long|publisher)
  kv=int8
  budget=6
  reserve=320
  ram_flags=(--ram-reserve-mib 1536)
  if [[ $profile == fast ]]; then spec=3; else prefill=256; fi
  if [[ $profile == long ]]; then ctx=409600; kv=nvfp4; prefill=auto; fi
  if [[ $profile == publisher ]]; then
   effort=xhigh
   temp=1.0
   ctx=8192
  fi;;
 original) ;;
 *) usage;;
esac
free_mib=$(nvidia-smi --id=0 --query-gpu=memory.free --format=csv,noheader,nounits)
[[ $free_mib =~ ^[0-9]+$ ]] || { echo 'Cannot read free GPU memory.' >&2; exit 1; }
mode=${1:-auto}
if ((free_mib<5000)); then
 if [[ $profile == publisher || $profile == long || $mode == mtp || $mode == dflash2 ]]; then
  echo "Only $free_mib MiB GPU memory available. This launcher reserves the requested profile for at least 5000 MiB free. Stop the other GPU workload or use quality baseline." >&2
  exit 1
 fi
 mode=baseline
 ctx=1024
 reserve=256
 vision=cpu
 kv=nvfp4
 prefill=64
 budget=4
 ram_flags=()
 echo "Shared GPU fallback: 1024 tokens, CPU vision, no drafting." >&2
fi
case "$mode" in
 baseline) flags=(--spec 0);;
 auto|mtp) flags=(--drafter mtp --spec "$spec");;
 dflash2) flags=(--drafter dflash2 --spec 2);;
esac
cd "${BASALT_HOME:-$HOME/Downloads/basalt-v0.12.0-linux-x64}"
exec bin/basalt serve --model "$model" --reasoning-effort "${VENUS_EFFORT:-$effort}" --temperature "${VENUS_TEMP:-$temp}" --top-p 0.95 --top-k 20 --host 127.0.0.1 --port "${VENUS_PORT:-8080}" --expert-profile data/profiles/qwen4exp-40x256.prof --kv "$kv" --max-context "$ctx" --prefill "$prefill" --vram-reserve-mib "$reserve" --prompt-cache 0 --ple-io direct --resident-budget-gib "$budget" "${ram_flags[@]}" --vision "$vision" "${flags[@]}"
