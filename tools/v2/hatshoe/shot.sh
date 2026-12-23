#!/bin/bash
# shot.sh out fig focus views px samples glb...   (runs through the shared queue)
o=$1;f=$2;c=$3;v=$4;p=$5;s=$6;shift 6
/home/claude/work/shared/heavy python3 /home/claude/maka/tools/v2/hatshoe/view.py $o --fig $f --focus $c --views $v --px $p --s $s ${DOWN:+--down $DOWN} --glb "$@" 2>&1 | grep -iE "error|trace"
