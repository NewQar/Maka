#!/bin/bash
# rebuild every leg canvas, board and close-up
cd "$(dirname "$0")"; gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC stitch.c -o stitch.so -lm; A=/home/claude/work/art
set -e
for d in ${@:-tecoma bungaraya melur}; do python3 run.py $d full && python3 board.py $d; done
python3 run.py tecoma close R 1 33 24 17 80 $A/closeup-tecoma.jpg; python3 run.py tecoma close R 11 25.5 16 10.5 100 $A/closeup-tecoma-rip.jpg
python3 run.py bungaraya close R 1 36 24 17 80 $A/closeup-bungaraya.jpg; python3 run.py melur close R 1 57 24 17 80 $A/closeup-melur.jpg
