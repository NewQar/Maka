#!/bin/bash
# Rebuild every shirt. First run on a fresh machine also needs the two CLO files parsed and the pattern outlines cut.
cd "$(dirname "$0")"; W=/home/claude/work/tees; mkdir -p $W
gcc -O3 -march=native -shared -fPIC ras.c -o /tmp/ras.so -lm; gcc -O3 -march=native -ffast-math -shared -fPIC sim.c -o /tmp/sim.so -lm; gcc -O2 readobj.c -o /tmp/readobj
[ -f $W/over.npz ] || python3 parse.py /home/claude/work/src/over/obj.obj $W/over.npz
[ -f $W/classic.npz ] || python3 parse.py "/mnt/user-data/uploads/MAKA 3D Assets/Hi_T-shirt.obj" $W/classic.npz
[ -f $W/loop-over-0.npz ] || python3 outline.py
[ -f $W/sdf-tall.npz ] || python3 sdf.py
for a in ${1:-tee-clo tee-classic lstee}; do for f in ${2:-tall petite}; do python3 make.py $a $f; done; done
