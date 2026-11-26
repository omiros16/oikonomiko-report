#!/bin/bash
# All the tests, one after the other (several use port 47321). Exit code 0 only if every one passed.
# usage: bash tests/run_all.sh            (the newest app/Oikonomiko_Report V*.html)
#        APP=path/to/X.html bash tests/run_all.sh
cd "$(dirname "$0")/.."
export LC_ALL=C.UTF-8 NODE_PATH=${NODE_PATH:-/opt/node22/lib/node_modules}
fail=0
run() { echo "== $*"; "$@" 2>&1 | grep -v '^\[agent-proxy\]\|^- \|connections through the agent proxy\|^For details'; [ "${PIPESTATUS[0]}" = 0 ] || fail=1; pkill -f tests/mock_helper.py 2>/dev/null; sleep 0.3; }
run python3 -I tests/ps_check.py helper/OikonomikoHelper.ps1 helper/install.ps1 helper/uninstall.ps1
run python3 -I tests/install_probe_test.py
run python3 -I tests/db_unlock_test.py
run node tests/mail_fill_test.js
run node tests/pdf_test.js
run node tests/security_test.js
run node tests/shared_test.js
run node tests/batch_mail_test.js
[ $fail = 0 ] && echo "ALL PASSED" || echo "SOME FAILED"
exit $fail
