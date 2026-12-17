"""Futoshiki Blitz solver for the make.fun bounty.

Reads one batch file from the input directory (MAKEFUN_INPUT_DIR, falling
back to /input) and writes the solved grids to the matching file in the
output directory (MAKEFUN_OUTPUT_DIR, falling back to /output).

Method: each cell keeps a bitmask of its possible values. A work queue
propagates every shrink: a cell reduced to one value removes that value
from its row and column, and every inequality pushes the other cell's
bound (the larger cell must exceed the smaller cell's minimum, the
smaller cell must stay below the larger cell's maximum), so bounds travel
through empty cells. Whenever the queue drains, each row and column is
scanned for hidden singles (a value that fits in only one cell of the
unit must go there, and a value that fits nowhere is a contradiction).
Search branches on the cell with the fewest values left (MRV, ties broken
toward the cell in the most inequalities), copying the mask list per
guess.
"""

import os
import sys

# Peers (same row or column) and units (rows and columns) per grid size,
# built once.
_PEERS = {}
_UNITS = {}


def peers_for(n):
    peers = _PEERS.get(n)
    if peers is None:
        peers = []
        for r in range(n):
            for c in range(n):
                cell_peers = [r * n + cc for cc in range(n) if cc != c]
                cell_peers += [rr * n + c for rr in range(n) if rr != r]
                peers.append(tuple(cell_peers))
        _PEERS[n] = peers
    return peers


def units_for(n):
    units = _UNITS.get(n)
    if units is None:
        units = [tuple(r * n + c for c in range(n)) for r in range(n)]
        units += [tuple(r * n + c for r in range(n)) for c in range(n)]
        _UNITS[n] = units
    return units


def propagate(masks, queue, peers, greater, lesser, units, full):
    """Apply queue-driven propagation in place; False on contradiction."""
    while queue:
        cell = queue.pop()
        mask = masks[cell]
        if mask == 0:
            return False
        if mask & (mask - 1) == 0:
            # Single value: remove it from the whole row and column.
            for peer in peers[cell]:
                peer_mask = masks[peer]
                if peer_mask & mask:
                    peer_mask &= ~mask
                    if peer_mask == 0:
                        return False
                    masks[peer] = peer_mask
                    queue.append(peer)
        # Inequality bounds: cells that must be larger than this one lose
        # every value up to this cell's minimum; cells that must be
        # smaller lose every value from this cell's maximum up.
        low = (mask & -mask).bit_length()  # minimum value still possible
        if greater[cell]:
            keep = ~((1 << low) - 1)
            for other in greater[cell]:
                other_mask = masks[other]
                trimmed = other_mask & keep
                if trimmed != other_mask:
                    if trimmed == 0:
                        return False
                    masks[other] = trimmed
                    queue.append(other)
        if lesser[cell]:
            high = mask.bit_length()  # maximum value still possible
            keep = (1 << (high - 1)) - 1
            for other in lesser[cell]:
                other_mask = masks[other]
                trimmed = other_mask & keep
                if trimmed != other_mask:
                    if trimmed == 0:
                        return False
                    masks[other] = trimmed
                    queue.append(other)
        if not queue:
            # Hidden singles: in each row and column, a value that fits
            # in only one cell must go there. The once/twice bitmask
            # trick finds those values in one pass over the unit; a
            # value missing from the unit entirely is a contradiction.
            for unit in units:
                once = 0
                twice = 0
                for cell in unit:
                    mask = masks[cell]
                    twice |= once & mask
                    once |= mask
                if once != full:
                    return False
                hidden = once & ~twice
                while hidden:
                    bit = hidden & -hidden
                    hidden ^= bit
                    for cell in unit:
                        if masks[cell] & bit:
                            if masks[cell] != bit:
                                masks[cell] = bit
                                queue.append(cell)
                            break
    return True


def search(masks, peers, greater, lesser, units, full, order):
    """Return a solved mask list, or None if this branch is dead."""
    # Branch on the open cell with the fewest values left. Cells are
    # scanned in inequality-degree order, so ties go to the most
    # constrained cell and the first two-value cell ends the scan.
    best = -1
    best_count = 9
    best_mask = 0
    for cell in order:
        mask = masks[cell]
        count = mask.bit_count()
        if 1 < count < best_count:
            best = cell
            best_count = count
            best_mask = mask
            if count == 2:
                break
    if best < 0:
        return masks
    remaining = best_mask
    while remaining:
        bit = remaining & -remaining
        remaining ^= bit
        trial = masks[:]
        trial[best] = bit
        if propagate(trial, [best], peers, greater, lesser, units, full):
            solved = search(trial, peers, greater, lesser, units, full, order)
            if solved is not None:
                return solved
    return None


def solve_puzzle(n, givens, inequalities):
    full = (1 << n) - 1
    masks = [full] * (n * n)
    greater = [[] for _ in range(n * n)]
    lesser = [[] for _ in range(n * n)]
    for a, b in inequalities:
        greater[a].append(b)
        lesser[b].append(a)
    queue = []
    for cell, value in enumerate(givens):
        if value:
            masks[cell] = 1 << (value - 1)
            queue.append(cell)
    # Cells in an inequality start with a bound to push even when empty
    # (the smaller side cannot be N, the larger side cannot be 1).
    queued = set(queue)
    for a, b in inequalities:
        for cell in (a, b):
            if cell not in queued:
                queued.add(cell)
                queue.append(cell)
    peers = peers_for(n)
    units = units_for(n)
    if not propagate(masks, queue, peers, greater, lesser, units, full):
        return None
    order = sorted(range(n * n),
                   key=lambda i: -(len(greater[i]) + len(lesser[i])))
    return search(masks, peers, greater, lesser, units, full, order)


def solve_batch(data):
    numbers = list(map(int, data.split()))
    pos = 0
    total = numbers[pos]
    pos += 1
    lines = []
    digits = "12345678"
    for _ in range(total):
        n = numbers[pos]
        k = numbers[pos + 1]
        pos += 2
        givens = numbers[pos:pos + n * n]
        pos += n * n
        inequalities = []
        for _ in range(k):
            r1, c1, r2, c2 = numbers[pos:pos + 4]
            pos += 4
            inequalities.append((r1 * n + c1, r2 * n + c2))
        masks = solve_puzzle(n, givens, inequalities)
        for r in range(n):
            row = masks[r * n:(r + 1) * n]
            lines.append(" ".join(digits[mask.bit_length() - 1] for mask in row))
    return "\n".join(lines) + "\n"


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = []
    if os.path.isdir(input_dir):
        names = [name for name in os.listdir(input_dir) if name.endswith(".in")]
    if names:
        name = names[0]
        with open(os.path.join(input_dir, name), "rb") as handle:
            data = handle.read()
        result = solve_batch(data)
        os.makedirs(output_dir, exist_ok=True)
        out_name = name[:-3] + ".out"
        with open(os.path.join(output_dir, out_name), "w") as handle:
            handle.write(result)
    else:
        # Local check by hand: read the batch from standard input.
        data = sys.stdin.buffer.read()
        if data.strip():
            sys.stdout.write(solve_batch(data))


if __name__ == "__main__":
    main()
