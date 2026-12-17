#!/bin/sh
# Rebuild the board from the netlist: place, route, clean up.
# Usage: JAVA=/opt/homebrew/opt/openjdk/bin/java tools/build_pcb.sh ~/tools/freerouting/freerouting-2.6.0.jar
# (Freerouting 2.6.0 needs Java 25+; with 2.1.0 on Java 21 the router leaves dozens of nets open.)
# Freerouting 2.1.0 sometimes writes a .ses that is missing wire segments or
# vias while reporting every net routed (worse with its optimizer on, and
# with --keep-tracks passes). So the optimizer stays off, each attempt routes
# from scratch, and an attempt is kept only if KiCad's DRC finds zero
# unconnected items right after the import; otherwise retry with another
# pass budget. The dangling-stub cleanup in finalize.py must only ever see a
# fully connected board, or it eats half-routes back to the pad.
set -e
cd "$(dirname "$0")/.."
KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
CLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
FR=${1:?pass the Freerouting jar path}
for MP in 100 150 80 120 60 200; do
    $KPY tools/gen_pcb.py 2>/dev/null | grep wrote
    $KPY tools/route.py export 2>/dev/null | grep dsn
    rm -f carrier.ses
    # Freerouting 2.1.0 sometimes ignores its own job timeout: run it in the background and kill it after 6 min
    ${JAVA:-java} -Djava.awt.headless=true -jar "$FR" -de carrier.dsn -do carrier.ses --gui.enabled=false > fr.log 2>&1 &
    FRPID=$!
    for _ in $(seq 1 36); do kill -0 $FRPID 2>/dev/null || break; sleep 10; done
    kill $FRPID 2>/dev/null || true
    grep incomplete_count fr.log | tail -1
    rm -f fr.log
    $KPY tools/route.py import 2>/dev/null | grep ses
    $CLI pcb drc --format json -o drc-import.json carrier.kicad_pcb >/dev/null 2>&1
    UNC=$(python3 -c "import json; print(len(json.load(open('drc-import.json'))['unconnected_items']))")
    rm -f drc-import.json
    echo "attempt -mp $MP: $UNC unconnected after import"
    [ "$UNC" = 0 ] && break
done
[ "$UNC" = 0 ] || { echo "no clean routing attempt"; exit 1; }
$KPY tools/finalize.py 2>/dev/null | grep -vE "Debug|Fontconfig|swig|assert"
