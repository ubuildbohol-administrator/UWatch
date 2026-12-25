B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; r(){ "$B" -b --factory-startup -P film3d.py -- "$@" 2>&1 | grep -E "Error|line [0-9]"; echo "$1 $(ls shots/$3 | wc -l)"; }
(r spin 62 spin; r glide 146 glide 50) & r desk 178 desk 178 & wait
