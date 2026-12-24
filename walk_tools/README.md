# walk_tools -- checking the 3D walk on this laptop

Headless Edge (Playwright) against the twin page served on its own. Nothing here is used by the
dashboard or the loop. Output goes to `frames/walk_test/` (local, git-ignored).

1. `python walk_tools/preview.py` -- the twin page on http://127.0.0.1:8652 (run it in the
   background; stop it after).
2. `python walk_tools/stairs_try.py` -- walks at the H Stairs, the Cafe Stairs and the genset's
   black steel stair from nine sides (holding W) and says whether each climb starts and lands on
   the next floor; then the genset yard and `fireDrill.check()`.
2b. `python walk_tools/drill_try.py` -- plays the fire drill from 10 random starts and 5 fixed
   ones (gaming area, basement, mosque, first floor): follows `fireDrill.path()` with the walk's
   own moves (walls and all), takes each stair it reaches, and prints done / NO PATH / STUCK.
3. `python walk_tools/walk_prof.py <tag>` -- the walk as a phone would run it (CPU 4x slower):
   fps and frames over 120 ms per phase, draw calls, and the functions that took the time.
   `python walk_tools/hitch_stacks.py frames/walk_test/prof_<tag>_cpu.json` lists each long busy
   stretch and what was on the stack (a long `prebuild` / `compactRoom` / `buildRoom` = building
   while walking; `findTall` + `Jl.compile` = a floor arriving, under the loading card).

Measured 13 Dec 2026 after the fixes: walking without a frame over 120 ms; a floor change
0.4-0.6 s under the loading card. Not yet measured on a real phone.

Since 23 Dec 2026 (all of them read `TWIN_PORT`, when 8652 is taken):

4. `python walk_tools/twin_prof.py <tag> [phone|laptop] [141] [load] [turn] [live] [walk] [leak]` -- the whole
   3D measured the same way before and after a change: opening, turning in every view, live figures, the walk.
   Run the old and the new one right after each other: the laptop is never idle.
5. `python walk_tools/twin_shots.py <folder> <tag> [phone]` and `tree_shots.py <folder> <tag> [phone] [hour=16]`
   -- the same views as pictures, to lay a change beside what was there. The folder under `frames/`.
6. `python walk_tools/far_shapes.py` and `make_trees.py` -- make `static/far` (light copies of the people and
   plants) and `static/trees`.
