env $1 python3 traffic.py > run.log 2>&1 || tail -5 run.log; python3 analyse.py | grep -E "E411|N4 |N25|N238|Lauzelle" | awk '{printf "%s %s med*11=%d\n",$1,$2,substr($0,index($0,"med=")+4,8)*11}'; python3 -c "
import json;E=json.load(open('roads.json'))['elements'];b=json.load(open('wf.json'))
print({E[i]['tags'].get('name')[:14]+str(i):round(b.get(str(i),0)*11) for i in (5817,7481,1000,6822,1799,6290)})"
