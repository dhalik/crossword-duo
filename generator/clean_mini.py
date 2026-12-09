import json
import random
import time
import re

def generate_clean_mini():
    with open('/opt/data/crossword-p2p/generator/everyday_words.json', 'r') as f:
        data = json.load(f)

    # 100% everyday words only (No Scrabble-only obscure jargon)
    words_4 = set(data['4'])
    words_5 = set(data['5'])

    # Build letter-position lookups
    fives_by_pos = [{c: [] for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'} for _ in range(5)]
    for w in words_5:
        for i, ch in enumerate(w):
            fives_by_pos[i][ch].append(w)

    fours_by_pos = [{c: [] for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'} for _ in range(4)]
    for w in words_4:
        for i, ch in enumerate(w):
            fours_by_pos[i][ch].append(w)

    # Classic NYT Mini Template:
    # . A A A A   (row 0: 4-letter Across)
    # A A A A A   (row 1: 5-letter Across)
    # A A A A A   (row 2: 5-letter Across)
    # A A A A A   (row 3: 5-letter Across)
    # A A A A .   (row 4: 4-letter Across)

    fives_list = list(words_5)
    fours_list = list(words_4)

    start_time = time.time()
    attempts = 0

    while time.time() - start_time < 10:
        attempts += 1
        w_r2 = random.choice(fives_list)
        w_r1 = random.choice(fives_list)
        if w_r1 == w_r2: continue
        w_r3 = random.choice(fives_list)
        if w_r3 in (w_r1, w_r2): continue

        # Down words 1, 2, 3 must be in words_5
        c1_cands = [w for w in fives_by_pos[1][w_r1[1]] if w[2] == w_r2[1] and w[3] == w_r3[1]]
        if not c1_cands: continue

        c2_cands = [w for w in fives_by_pos[1][w_r1[2]] if w[2] == w_r2[2] and w[3] == w_r3[2]]
        if not c2_cands: continue

        c3_cands = [w for w in fives_by_pos[1][w_r1[3]] if w[2] == w_r2[3] and w[3] == w_r3[3]]
        if not c3_cands: continue

        random.shuffle(c1_cands)
        random.shuffle(c2_cands)
        random.shuffle(c3_cands)

        for down1 in c1_cands[:20]:
            for down2 in c2_cands[:20]:
                for down3 in c3_cands[:20]:
                    if len({down1, down2, down3, w_r1, w_r2, w_r3}) < 6: continue

                    # Row 0: 4-letter word starting with down1[0], down2[0], down3[0]
                    p0 = down1[0] + down2[0] + down3[0]
                    r0_cands = [w for w in fours_by_pos[0][p0[0]] if w[1] == p0[1] and w[2] == p0[2]]
                    if not r0_cands: continue

                    # Row 4: 4-letter word starting with down1[4], down2[4], down3[4]
                    p4 = down1[4] + down2[4] + down3[4]
                    r4_cands = [w for w in fours_by_pos[0][p4[0]] if w[1] == p4[1] and w[2] == p4[2]]
                    if not r4_cands: continue

                    for w_r0 in r0_cands[:10]:
                        for w_r4 in r4_cands[:10]:
                            # Col 0 (4 letters)
                            down0 = w_r1[0] + w_r2[0] + w_r3[0] + w_r4[0]
                            if down0 not in words_4: continue

                            # Col 4 (4 letters)
                            down4 = w_r0[3] + w_r1[4] + w_r2[4] + w_r3[4]
                            if down4 not in words_4: continue

                            puzzle_words = {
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

                            all_answers = [c['answer'] for c in puzzle_words['across'] + puzzle_words['down']]
                            if len(set(all_answers)) == 10:
                                grid = [
                                    ['.', w_r0[0], w_r0[1], w_r0[2], w_r0[3]],
                                    list(w_r1),
                                    list(w_r2),
                                    list(w_r3),
                                    [w_r4[0], w_r4[1], w_r4[2], w_r4[3], '.']
                                ]
                                return grid, puzzle_words

    return None, None

def verify_clue(word, clue_text):
    """Programmatic validator: strictly prevents the answer or its stem from appearing in the clue."""
    clean_clue = re.sub(r'[^a-zA-Z\s]', ' ', clue_text.lower()).split()
    target = word.lower()
    
    # Check exact match
    if target in clean_clue:
        return False
        
    # Check 4+ letter prefix match (e.g. 'walk' in 'walking')
    if len(target) >= 4:
        stem = target[:4]
        for w in clean_clue:
            if len(w) >= 4 and w[:4] == stem:
                return False
                
    return True

if __name__ == '__main__':
    grid, puzzle_words = generate_clean_mini()
    if grid:
        print("--- 100% EVERYDAY ENGLISH 5x5 MINI ---")
        for row in grid:
            print("  " + " ".join(row))
        print("\nAcross:")
        for c in puzzle_words['across']:
            print(f"  {c['num']}-Across ({c['len']}): {c['answer']}")
        print("\nDown:")
        for c in puzzle_words['down']:
            print(f"  {c['num']}-Down ({c['len']}): {c['answer']}")
