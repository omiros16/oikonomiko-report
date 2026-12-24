#!/bin/bash
# All the tests. Exit code 0 only if every one passed. They do not depend on each other: four groups run at the same
# time, each with its own ports (PORT_ADD); about 4 minutes, as long as shared_test.js waits for its retries.
# usage: bash tests/run_all.sh            (the newest app/Oikonomiko_Report V*.html)
#        APP=path/to/X.html bash tests/run_all.sh
cd "$(dirname "$0")/.."
export LC_ALL=C.UTF-8 NODE_PATH=${NODE_PATH:-/opt/node22/lib/node_modules}
out=$(mktemp -d)
run() { echo "== $*"; "$@" 2>&1 | grep -v '^\[agent-proxy\]\|^- \|connections through the agent proxy\|^For details'; [ "${PIPESTATUS[0]}" = 0 ] || echo "$*" >> "$out/failed"; }
group() { local add=$1; shift; for t in "$@"; do PORT_ADD=$add run node "tests/$t" >> "$out/$add.txt" 2>&1; done; }
run python3 -I tests/ps_check.py helper/OikonomikoHelper.ps1 helper/install.ps1 helper/uninstall.ps1
group 1000 shared_test.js &
group 2000 tax_test.js tax_shared_test.js &
group 3000 fixes_test.js &
group 4000 drop_test.js mail_fill_test.js pdf_test.js template_clean_test.js batch_mail_test.js &
wait
cat "$out"/[1-4]000.txt
# tests/ui_same_test.js: only for a version that must not change the screens
[ -e "$out/failed" ] && { echo "SOME FAILED:"; cat "$out/failed"; exit 1; }
echo "ALL PASSED"
