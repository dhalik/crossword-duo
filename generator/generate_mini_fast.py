import json
import random
import time
import re

def generate_mini_puzzle(max_seconds=15):
    with open('/opt/data/crossword-p2p/generator/scored_words.json', 'r') as f:
        data = json.load(f)

    # Standard 180-degree symmetrical 5x5 Mini layouts ('.' = black square)
    TEMPLATES = [
        # Template A: Open corners (classic NYT style)
        {
            'grid': [
                ['.', ' ', ' ', ' ', ' '],
                [' ', ' ', ' ', ' ', ' '],
                [' ', ' ', ' ', ' ', ' '],
                [' ', ' ', ' ', ' ', ' '],
                [' ', ' ', ' ', ' ', '.']
            ],
            'across': [(0, 1, 4), (1, 0, 5), (2, 0, 5), (3, 0, 5), (4, 0, 4)],
            'down':   [(1, 0, 4), (0, 1, 5), (0, 2, 5), (0, 3, 5), (0, 4, 4)]
        }
    ]

    common = set(data['common'])
    all_4 = data['4']
    all_5 = data['5']

    # Index 5-letter words by position: pos -> char -> list
    fives_by_pos = [{c: [] for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'} for _ in range(5)]
    for w in all_5:
        for i, ch in enumerate(w):
            fives_by_pos[i][ch].append(w)

    fours_by_pos = [{c: [] for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'} for _ in range(4)]
    for w in all_4:
        for i, ch in enumerate(w):
            fours_by_pos[i][ch].append(w)

    fours_set = set(all_4)

    # Seed list for central across words: prioritize common, lively words
    seed_fives = [w for w in all_5 if w in common]
    random.shuffle(seed_fives)

    start_time = time.time()
    attempts = 0

    while time.time() - start_time < max_seconds:
        attempts += 1
        w_r2 = random.choice(seed_fives)
        w_r1 = random.choice(seed_fives)
        if w_r1 == w_r2: continue
        w_r3 = random.choice(seed_fives)
        if w_r3 in (w_r1, w_r2): continue

        # Down words 1, 2, 3 must intersect
        c1_cands = [w for w in fives_by_pos[1][w_r1[1]] if w[2] == w_r2[1] and w[3] == w_r3[1]]
        if not c1_cands: continue

        c2_cands = [w for w in fives_by_pos[1][w_r1[2]] if w[2] == w_r2[2] and w[3] == w_r3[2]]
        if not c2_cands: continue

        c3_cands = [w for w in fives_by_pos[1][w_r1[3]] if w[2] == w_r2[3] and w[3] == w_r3[3]]
        if not c3_cands: continue

        # Prefer common words
        c1_cands.sort(key=lambda w: (w in common), reverse=True)
        c2_cands.sort(key=lambda w: (w in common), reverse=True)
        c3_cands.sort(key=lambda w: (w in common), reverse=True)

        for down1 in c1_cands[:15]:
            for down2 in c2_cands[:15]:
                for down3 in c3_cands[:15]:
                    if len({down1, down2, down3, w_r1, w_r2, w_r3}) < 6: continue

                    p0 = down1[0] + down2[0] + down3[0]
                    r0_cands = [w for w in fours_by_pos[0][p0[0]] if w[1] == p0[1] and w[2] == p0[2]]
                    if not r0_cands: continue

                    p4 = down1[4] + down2[4] + down3[4]
                    r4_cands = [w for w in fours_by_pos[0][p4[0]] if w[1] == p4[1] and w[2] == p4[2]]
                    if not r4_cands: continue

                    r0_cands.sort(key=lambda w: (w in common), reverse=True)
                    r4_cands.sort(key=lambda w: (w in common), reverse=True)

                    for w_r0 in r0_cands[:15]:
                        for w_r4 in r4_cands[:15]:
                            down0 = w_r1[0] + w_r2[0] + w_r3[0] + w_r4[0]
                            if down0 not in fours_set: continue

                            down4 = w_r0[3] + w_r1[4] + w_r2[4] + w_r3[4]
                            if down4 not in fours_set: continue

                            all_words = [w_r0, w_r1, w_r2, w_r3, w_r4, down0, down1, down2, down3, down4]
                            if len(set(all_words)) != 10: continue

                            # Score puzzle by percentage of everyday common words
                            common_count = sum(1 for w in all_words if w in common)
                            
                            # Require at least 8 out of 10 words to be everyday words
                            if common_count >= 8:
                                grid = [
                                    ['.', w_r0[0], w_r0[1], w_r0[2], w_r0[3]],
                                    list(w_r1),
                                    list(w_r2),
                                    list(w_r3),
                                    [w_r4[0], w_r4[1], w_r4[2], w_r4[3], '.']
                                ]
                                puzzle = {
                                    'title': 'Daily Duo Mini',
                                    'size': {'rows': 5, 'cols': 5},
                                    'title': 'Daily Mini',
                                'author': 'Crossword Duo',
                                'type': 'mini',
                                'difficulty': 'Easy',
                                'rating': 4.8,
                                'common_ratio': f'{common_count}/10',
                                    'grid': ["".join(r) for r in grid],
                                    'across': [
                                        {'num': 1, 'row': 0, 'col': 1, 'len': 4, 'answer': w_r0},
                                        {'num': 5, 'row': 1, 'col': 0, 'len': 5, 'answer': w_r1},
                                        {'num': 6, 'row': 2, 'col': 0, 'len': 5, 'answer': w_r2},
                                        {'num': 7, 'row': 3, 'col': 0, 'len': 5, 'answer': w_r3},
                                        {'num': 8, 'row': 4, 'col': 0, 'len': 4, 'answer': w_r4}
                                    ],
                                    'down': [
                                        {'num': 1, 'row': 1, 'col': 0, 'len': 4, 'answer': down0},
                                        {'num': 2, 'row': 0, 'col': 1, 'len': 5, 'answer': down1},
                                        {'num': 3, 'row': 0, 'col': 2, 'len': 5, 'answer': down2},
                                        {'num': 4, 'row': 0, 'col': 3, 'len': 5, 'answer': down3},
                                        {'num': 5, 'row': 0, 'col': 4, 'len': 4, 'answer': down4}
                                    ]
                                }
                                return puzzle

    return None

if __name__ == '__main__':
    puz = generate_mini_puzzle()
    if puz:
        print("--- GENERATED HIGH-QUALITY 5x5 MINI ---")
        print("Everyday Common Word Score:", puz['common_ratio'])
        for r in puz['grid']:
            print("  " + " ".join(r))
        print("\nAcross:")
        for c in puz['across']:
            print(f"  {c['num']}-Across: {c['answer']}")
        print("\nDown:")
        for c in puz['down']:
            print(f"  {c['num']}-Down:   {c['answer']}")
