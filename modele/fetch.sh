#!/bin/bash
# $1 out file, $2 query
for i in $(seq 1 14); do for h in overpass.private.coffee overpass.kumi.systems; do
 curl -s -m 150 --data-urlencode "data=$2" https://$h/api/interpreter -o "$1.tmp"
 if python3 -c "import json,sys;d=json.load(open('$1.tmp'));sys.exit(0 if d.get('elements') else 1)" 2>/dev/null; then mv "$1.tmp" "$1"; echo ok $1 $h try$i; exit 0; fi
 sleep 5; done; done; echo FAIL $1; exit 1
