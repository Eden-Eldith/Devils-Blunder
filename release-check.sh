#!/bin/sh
# Keep the large native jobs sequential so their memory budgets do not overlap.
set -eu
cd "$(dirname "$0")"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-3}" OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
case "${1:-check}" in
    check|full) ;;
    *) echo 'Usage: sh release-check.sh [check|full]' >&2; exit 2 ;;
esac
python tests/release.py
sh check.sh
sh fitted/reproduce.sh verify
python verification/compare.py
python verification/compare.py --controller
python verification/compare.py --algebra-seed
python verification/reconcile.py
sh initial-bounds/check.sh
if [ "${1:-check}" = full ]; then
    sh reproduce.sh original
    sh reproduce.sh algebra
    sh reproduce.sh
    sh fitted/reproduce.sh study
    sh fitted/reproduce.sh paired
    sh fitted/reproduce.sh targets
    tmp=$(mktemp -d)
    trap 'rm -rf "$tmp"' EXIT
    trap 'exit 1' INT TERM HUP
    for run in original algebra controller backup-162 fit-best novelty-best backup-best; do
        case "$run" in
            original) seed=certificate.txt; dir=extra-checks ;;
            controller|algebra) dir=$run/result; seed=$dir/certificate.txt ;;
            *) dir=fitted/result/$run; seed=$dir.txt ;;
        esac
        echo "Replaying $run"
        sh extra-checks/run.sh "$seed" > "$tmp/scalar"
        cmp "$tmp/scalar" "$dir/replay.log"
        sh extra-checks/batch.sh "$run"
    done
fi
echo "Release checks passed (${1:-check})."
