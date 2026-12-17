"""Fastest maze shortest-path solver.

Hybrid strategy, chosen per maze from its wall density:

* No walls at all: the answer is the Manhattan distance.
* Dense mazes (perfect mazes, serpentines, dense random walls), where the
  shortest path is long compared with the grid and frontiers stay narrow:
  bidirectional breadth-first search over a padded byte grid, always
  expanding the smaller frontier one level at a time.
* Open mazes (open grids, pillar lattices, rooms, sparse random walls),
  where the path is short compared with the area and frontiers are wide:
  breadth-first search over Python integers used as bit sets, one whole
  level per big-integer shift/or/and.  Before committing to that, a short
  per-cell bidirectional probe runs first: if S or E sits in a small closed
  region the probe exhausts it and answers -1 at once, and if both sides
  grow large the probe tells the bit-set search which end to start from.

The maze bytes are used in place: rows are separated by a newline byte that
acts as the extra wall column, so a cell's four neighbours are always at
offsets -W, +W, -1, +1 with W = columns + 1 and no edge checks are needed.
"""

import os

# Byte translations applied to a whole maze at once (C speed).
# For the per-cell search: wall and newline -> 1, open/S/E -> 0.
_CELL_TABLE = bytes.maketrans(b"#\nSE.", b"\x01\x01\x00\x00\x00")
# For the bit-set search: wall and newline -> '0', open/S/E -> '1', so the
# translated maze parses directly as a binary integer, one bit per cell.
_BIT_TABLE = bytes.maketrans(b"#\nSE.", b"00111")


def _bidirectional(maze, width, start, exit_, budget):
    """Bidirectional BFS over cells.

    Returns the shortest-path length, or -1 when there is no path.  When
    ``budget`` is not None and the two searches together have visited more
    than ``budget`` cells without meeting or exhausting, returns a tuple
    ``(frontier_a, frontier_b)`` of the two current frontier sizes instead,
    so the caller can switch strategy.
    """
    grid = bytearray(b"\x01" * width)
    grid += maze.translate(_CELL_TABLE)
    grid += b"\x01" * width
    start += width
    exit_ += width
    grid[start] = 2
    grid[exit_] = 3
    front_a = [start]
    front_b = [exit_]
    head_a = head_b = 0
    dist_a = dist_b = 0
    append_a = front_a.append
    append_b = front_b.append
    while head_a < len(front_a) and head_b < len(front_b):
        if budget is not None and len(front_a) + len(front_b) > budget:
            return (len(front_a) - head_a, len(front_b) - head_b)
        if len(front_a) - head_a <= len(front_b) - head_b:
            dist_a += 1
            end = len(front_a)
            level = front_a[head_a:end]
            head_a = end
            total = dist_a + dist_b
            for cell in level:
                nxt = cell - width
                mark = grid[nxt]
                if not mark:
                    grid[nxt] = 2
                    append_a(nxt)
                elif mark == 3:
                    return total
                nxt = cell + width
                mark = grid[nxt]
                if not mark:
                    grid[nxt] = 2
                    append_a(nxt)
                elif mark == 3:
                    return total
                nxt = cell - 1
                mark = grid[nxt]
                if not mark:
                    grid[nxt] = 2
                    append_a(nxt)
                elif mark == 3:
                    return total
                nxt = cell + 1
                mark = grid[nxt]
                if not mark:
                    grid[nxt] = 2
                    append_a(nxt)
                elif mark == 3:
                    return total
        else:
            dist_b += 1
            end = len(front_b)
            level = front_b[head_b:end]
            head_b = end
            total = dist_a + dist_b
            for cell in level:
                nxt = cell - width
                mark = grid[nxt]
                if not mark:
                    grid[nxt] = 3
                    append_b(nxt)
                elif mark == 2:
                    return total
                nxt = cell + width
                mark = grid[nxt]
                if not mark:
                    grid[nxt] = 3
                    append_b(nxt)
                elif mark == 2:
                    return total
                nxt = cell - 1
                mark = grid[nxt]
                if not mark:
                    grid[nxt] = 3
                    append_b(nxt)
                elif mark == 2:
                    return total
                nxt = cell + 1
                mark = grid[nxt]
                if not mark:
                    grid[nxt] = 3
                    append_b(nxt)
                elif mark == 2:
                    return total
    return -1


def _bitset(maze, width, start, exit_):
    """Breadth-first search with the frontier held in a Python integer.

    Bit i of the integer is cell i of the maze bytes (the newline bytes are
    wall bits, which is what stops a left/right step wrapping to the next
    row).  One level is four shifts and a mask against the still-unvisited
    open cells.
    """
    bits = maze.translate(_BIT_TABLE)
    open_cells = int(bits, 2)
    top = len(bits) - 1
    frontier = 1 << (top - start)
    target = 1 << (top - exit_)
    unvisited = open_cells ^ frontier
    dist = 0
    while frontier:
        dist += 1
        frontier = (
            (frontier << 1) | (frontier >> 1)
            | (frontier << width) | (frontier >> width)
        ) & unvisited
        if frontier & target:
            return dist
        unvisited ^= frontier
    return -1


def solve(maze):
    """Shortest path from S to E in one maze (bytes, rows joined by LF)."""
    cols = maze.find(b"\n")
    if cols < 0:
        cols = len(maze)
    width = cols + 1
    rows = (len(maze) + 1) // width
    start = maze.find(83)  # 'S'
    exit_ = maze.find(69)  # 'E'
    walls = maze.count(35)  # '#'
    start_row, start_col = divmod(start, width)
    exit_row, exit_col = divmod(exit_, width)
    manhattan = abs(start_row - exit_row) + abs(start_col - exit_col)
    if not walls or manhattan == 1:
        return manhattan
    if rows == 1 or cols == 1:
        # A straight corridor: reachable exactly when no wall sits
        # between S and E along the line.
        lo, hi = (start, exit_) if start < exit_ else (exit_, start)
        return -1 if maze.find(35, lo, hi) >= 0 else manhattan
    area = rows * cols
    if walls * 100 >= area * 32:
        # Dense: long paths, narrow frontiers -> per-cell bidirectional.
        return _bidirectional(maze, width, start, exit_, None)
    # Open: probe per-cell first (catches a closed-off S or E cheaply),
    # then widen whole levels at a time with bit sets.
    budget = area // 16
    if budget < 200:
        budget = 200
    elif budget > 2500:
        budget = 2500
    probe = _bidirectional(maze, width, start, exit_, budget)
    if type(probe) is int:
        return probe
    frontier_a, frontier_b = probe
    if frontier_a <= frontier_b:
        return _bitset(maze, width, start, exit_)
    return _bitset(maze, width, exit_, start)


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    for name in sorted(os.listdir(input_dir)):
        if not name.endswith(".in"):
            continue
        with open(os.path.join(input_dir, name), "rb") as handle:
            data = handle.read()
        answers = [
            str(solve(maze))
            for maze in data.strip(b"\n").split(b"\n\n")
            if maze
        ]
        out_name = name[:-3] + ".out"
        with open(os.path.join(output_dir, out_name), "w") as handle:
            handle.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main()
