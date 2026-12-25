B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; r(){ "$B" -b --factory-startup -P film3d.py -- "$@" 2>&1 | grep -E "Error|line [0-9]"; echo "$1 $(ls shots/$3 | wc -l)"; }
(r spin 80 spin; r press 48 press) & (r glide 119 glide 40) & (r desk 207 desk 82) & wait
