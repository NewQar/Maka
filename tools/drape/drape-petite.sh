#!/bin/bash
cd /tmp/drape; export FIG=petite RIG=/tmp/rig/rig-petite.npz
run() { n=$1; gr=$2; st=$3; shift 3
  echo "== $n $(date +%T)"; python3 prep.py $n "$@" 2>&1 | grep -E "cloth " ; python3 -I sim.py $n $gr $st 2>&1 | grep -E "done|Error"; SMOOTH=60 python3 post.py $n | tail -2; }
PIN_TOP=0.035 GRADE=1,1,1 SRC=transfer STRAIGHT=0 INFL=0.004 run pants 10 30 0 0 0 1.0
GRADE=1,1,1 SRC=transfer STRAIGHT=0 INFL=0.012 run tee-classic 10 40 0 0 0 1.0
GRADE=1,1,1 SRC=transfer STRAIGHT=0 INFL=0.015 run hoodie-clo-down 10 30 0 0 0 1.0
GRADE=1,1,1 SRC=transfer STRAIGHT=0 INFL=0.015 run hoodie-clo-up 10 30 0 0 0 1.0
echo FINISHED
