"""Treat all occurrences of a digit as one permutation of the columns.

Choose a set of digits for each cage, restricting the possible permutations
of each digit. Then choose one permutation per digit, disjoint in cells.
"""

import os
from itertools import combinations, permutations


def prepare():
    tables = {}
    rows = []
    width = 1
    for n in range(1, 7):
        # Bit i of rows[r][c] says permutation i visits (r,c). Lexicographic
        # order gives n blocks by first column, each with (n-1)! bits.
        # The first c blocks use a smaller column first, so c becomes c-1
        # in their subproblem. Block c cannot use c again. Later blocks
        # keep index c. Multiplication by repeat[c] copies a block c times.
        block = (1 << width) - 1
        repeat = [((1 << (width*i)) - 1) // block for i in range(n+1)]
        smaller = rows
        rows = [[block << (width*c) for c in range(n)]]
        for row in smaller:
            pairs = zip([0] + row, row + [0])
            rows.append([left * repeat[c] | right * (repeat[n] - repeat[c+1])
                         for c, (left, right) in enumerate(pairs)])
        width *= n
        if n < 4:
            continue

        # Store the required and excluded digits of each possible cage.
        groups = {}
        for k in range(1, n+1):
            for digits in combinations(range(n), k):
                key = f'{sum(digits)+k} {k}'.encode()
                others = [d for d in range(n) if d not in digits]
                groups.setdefault(key, []).append((digits, others))
        tables[n] = (rows, (1 << width)-1, list(permutations(range(n))),
                     [0] * width, groups)
    return tables


def choose_cages(domains, choices, depth, table):
    # Try digit sets only while every digit has a possible placement.
    if depth == len(choices):
        return search(domains, table)
    hit, miss, options = choices[depth]
    for digits, others in options:
        child = domains.copy()
        for d in digits:
            child[d] &= hit
            if not child[d]:
                break
        else:
            for d in others:
                child[d] &= miss
            if 0 not in child:
                result = choose_cages(child, choices, depth+1, table)
                if result:
                    return result


def search(domains, table):
    # Each domain is a bitset of permutations for one remaining digit.
    rows, full, placements, compatible, _ = table
    if len(domains) == 1:
        return [placements[domains[0].bit_length()-1]]
    # Remove the most constrained digit and reinsert it in the same
    # position on success, so the caller receives the digits in order.
    masks = min(domains, key=int.bit_count)
    pick = domains.index(masks)
    domains.pop(pick)
    while masks:
        index = masks.bit_length()-1
        allowed = compatible[index]
        if not allowed:
            # Cache disjointness across all puzzles of this size.
            conflict = 0
            for row, c in zip(rows, placements[index]):
                conflict |= row[c]
            allowed = compatible[index] = full ^ conflict
        child = [mask & allowed for mask in domains]
        if 0 not in child:
            result = search(child, table)
            if result:
                result.insert(pick, placements[index])
                return result
        masks ^= 1 << index


def solve(n, m, lines, table):
    rows, full, _, _, groups = table
    base = [full] * n
    choices = []
    repeated = 0
    for _ in range(m):
        line = next(lines)
        # Only the target can have two digits. The rest is single digits
        # separated by exactly one space, so read coordinates in place.
        end = 3 if line[1] == 32 else 4
        options = groups[line[:end]]
        hit = 0
        for i in range(end+1, len(line), 4):
            cell = rows[line[i]-48][line[i+2]-48]
            repeated |= hit & cell
            hit |= cell
        miss = full ^ hit
        if len(options) == 1:
            digits, others = options[0]
            for d in digits:
                base[d] &= hit
            for d in others:
                base[d] &= miss
        else:
            choices.append((hit, miss, options))

    # Reject placements that revisit any cage, even across rows and columns.
    valid = full ^ repeated
    domains = [mask & valid for mask in base]
    result = choose_cages(domains, choices, 0, table)
    board = [''] * (n*n)
    for digit, columns in zip('123456', result):
        for r, c in enumerate(columns):
            board[r*n+c] = digit
    return board


def main():
    src = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    dst = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    name, = os.listdir(src)
    with open(os.path.join(src, name), 'rb') as f:
        lines = iter(f.read().splitlines())
    tables = prepare()
    output = []
    for _ in range(int(next(lines))):
        n, m = map(int, next(lines).split())
        board = solve(n, m, lines, tables[n])
        for i in range(0, n*n, n):
            output.append(' '.join(board[i:i+n]))
    with open(os.path.join(dst, name[:-3] + '.out'), 'w') as f:
        f.write('\n'.join(output) + '\n')


if __name__ == '__main__':
    main()
