# Maze Shortest-Path Sprint

Entry for the make.fun bounty "Fastest Python 3.13 Maze Shortest-Path Solver".

[![make.fun · u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/ansyahh/maze-shortest-path-sprint/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/ansyahh/maze-shortest-path-sprint/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

Bounty: https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447

`main.py` reads the one input file in `/input` (or `MAKEFUN_INPUT_DIR`),
which holds one or more grid mazes separated by an empty line, and writes
one answer per maze to `/output` (or `MAKEFUN_OUTPUT_DIR`): the number of
moves in a shortest path from `S` to `E`, or `-1` when `E` is unreachable.

It picks its search per maze from the wall density. A maze with no walls is
answered with the Manhattan distance. Dense mazes (perfect mazes,
serpentines, dense random walls), where paths are long and frontiers narrow,
get a bidirectional breadth-first search over a padded byte grid that always
expands the smaller frontier. Open mazes (open grids, pillar lattices,
rooms, sparse random walls), where paths are short compared with the area,
get a breadth-first search over Python integers used as bit sets — one whole
level per big-integer shift/or/and — after a short per-cell bidirectional
probe that answers `-1` at once when `S` or `E` sits in a small closed
region and otherwise picks which end the bit-set search starts from. The
newline bytes between rows double as the extra wall column, so neighbours
are always at fixed offsets and no edge checks are needed. No dependencies.
