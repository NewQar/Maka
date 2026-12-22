cd /tmp/cut; unset PXM; for n in $(python3 -c "import json;print(*json.load(open('/tmp/cut/s/conf.json')))"); do python3 s/render.py $n $n 64 >r/$n.log 2>&1; done; touch r/done
