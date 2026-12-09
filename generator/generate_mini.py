import json
import random

# Standard 180-degree symmetrical 5x5 Mini layouts ('.' = black square, ' ' = open letter)
MINI_TEMPLATES = [
    # Template 1: Open corner cuts (classic NYT Mini style)
    [
        ".    ",
        "     ",
        "     ",
        "     ",
        "    ."
    ],
    # Template 2: Two symmetrical opposite blocks
    [
        "     ",
        ".    ",
        "     ",
        "    .",
        "     "
    ],
    # Template 3: Symmetrical 4-block layout
    [
        ".   .",
        "     ",
        "     ",
        "     ",
        ".   ."
    ],
    # Template 4: Center block
    [
        "     ",
        "     ",
        "  .  ",
        "     ",
        "     "
    ]
]

def load_wordlist():
    with open('/opt/data/crossword-p2p/generator/mini_wordlist.json', 'r') as f:
        data = json.load(f)
    return data

def extract_slots(grid):
    rows = len(grid)
    cols = len(grid[0])
    across_slots = []
    down_slots = []

    # Across slots
    for r in range(rows):
        start = None
        for c in range(cols):
            if grid[r][c] != '.':
                if start is None:
                    start = c
            else:
                if start is not None and (c - start) >= 3:
                    across_slots.append(('A', r, start, c - start))
                start = None
        if start is not None and (cols - start) >= 3:
            across_slots.append(('A', r, start, cols - start))

    # Down slots
    for c in range(cols):
        start = None
        for r in range(rows):
            if grid[r][c] != '.':
                if start is None:
                    start = r
            else:
                if start is not None and (r - start) >= 3:
                    down_slots.append(('D', start, c, r - start))
                start = None
        if start is not None and (rows - start) >= 3:
            down_slots.append(('D', start, c, rows - start))

    return across_slots, down_slots

def solve_mini(template, word_dict):
    grid = [list(row) for row in template]
    rows = len(grid)
    cols = len(grid[0])

    across_slots, down_slots = extract_slots(template)
    all_slots = across_slots + down_slots
    # Sort slots by length descending to fill larger constraints first
    all_slots.sort(key=lambda s: s[3], reverse=True)

    words_by_len = {
        3: list(set(word_dict['3'])),
        4: list(set(word_dict['4'])),
        5: list(set(word_dict['5']))
    }

    used_words = set()

    def get_pattern(slot):
        dir_type, r, c, length = slot
        pat = []
        for i in range(length):
            curr_r = r if dir_type == 'A' else r + i
            curr_c = c + i if dir_type == 'A' else c
            val = grid[curr_r][curr_c]
            pat.append(val if val != ' ' else '.')
        return ''.join(pat)

    def matches(word, pattern):
        for w_char, p_char in zip(word, pattern):
            if p_char != '.' and w_char != p_char:
                return False
        return True

    def backtrack(slot_idx):
        if slot_idx == len(all_slots):
            return True

        slot = all_slots[slot_idx]
        dir_type, r, c, length = slot
        pattern = get_pattern(slot)

        # Candidates matching pattern
        candidates = [w for w in words_by_len[length] if w not in used_words and matches(w, pattern)]
        random.shuffle(candidates)

        for word in candidates:
            # Save original letters to restore on backtrack
            original = []
            for i in range(length):
                curr_r = r if dir_type == 'A' else r + i
                curr_c = c + i if dir_type == 'A' else c
                original.append(grid[curr_r][curr_c])
                grid[curr_r][curr_c] = word[i]

            used_words.add(word)

            if backtrack(slot_idx + 1):
                return True

            # Undo
            used_words.remove(word)
            for i in range(length):
                curr_r = r if dir_type == 'A' else r + i
                curr_c = c + i if dir_type == 'A' else c
                grid[curr_r][curr_c] = original[i]

        return False

    if backtrack(0):
        return ["".join(row) for row in grid]
    return None

if __name__ == "__main__":
    words = load_wordlist()
    # Try random template
    template = random.choice(MINI_TEMPLATES)
    print("Trying template:")
    for row in template:
        print(f"'{row}'")

    result = solve_mini(template, words)
    if result:
        print("\nSuccessfully generated 5x5 Mini grid:")
        for row in result:
            print(" ".join(row))
    else:
        print("Failed to find solution, retrying...")
