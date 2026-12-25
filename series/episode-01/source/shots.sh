B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; r(){ "$B" -b --factory-startup -P film3d.py -- "$@" 2>&1 | grep -E "Error|Traceback"; echo "$1 $(ls shots/$3 | wc -l)"; }
(r desk 189 desk 108) & (r press 48 press; r heads 92 heads 20; r gavel 66 gavel 48; r end 142 end) & wait
