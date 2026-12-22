#!/bin/sh
# Service（order-api）に6回たずねて、どの Pod が答えたかを表示する。
# クラスタの中に、たずねるための Pod（client）を一時的に作り、終わったら消す。
kubectl run client --rm -i --quiet --restart=Never \
  --image=cafe-order-api:1.0 --image-pull-policy=IfNotPresent -- \
  python -c '
import json, urllib.request
for i in range(6):
    r = json.loads(urllib.request.urlopen("http://order-api/").read())
    print(r["pod"], r["version"])
'
