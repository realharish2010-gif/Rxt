#!/bin/bash
# Renders every picture in public/world again (a few hours on 4 processors). One picture: run its line on its own.
#   BUDDY_KIT=/path/to/rxt-tiny-money-world/scripts bash all.sh
cd "$(dirname "$0")" || exit 1
for l in midday night evening morning; do for y in front mid back; do
  python3 hero.py $y $l wide 2200 30 w-$l-$y; python3 hero.py $y $l tall 900 30 t-$l-$y
done; done
for a in sun moon chute "cloud 0" "cloud 1" "cloud 2" "cloud 3" coin; do python3 items.py $a; done
python3 ship.py all -60,-55,-50,-45,-40,-35,-30,-25,-20,-15,-10,-5,0,5,10,15 1000 28 ship
python3 ship.py front -20 1000 28 ship-front; python3 ship.py back -20 1000 28 ship-back
for w in plan make approve learn stamp new queue genres music posts learning trends runs alerts reports audit; do python3 isles.py $w 900 30; done
for w in w5 w3 w2 w1; do python3 scale.py $w 320 40; done; python3 scale.py like 200 40; python3 scale.py pan 620 40; python3 scale.py base 1000 36
for w in happy think wow; do python3 buddies.py $w 460 48; done
python3 desk.py dim 1900 40; python3 desk.py lit 1900 40
python3 export.py land ship bits coins scale isles desk buddies
