import json
import random
import time

def generate_5x5_mini():
    with open('/opt/data/crossword-p2p/generator/mini_wordlist.json', 'r') as f:
        data = json.load(f)

    # High priority common words
    common_5 = set(data.get('common_5', []))
    all_5 = data['5']
    all_4 = set(data['4'])
    all_3 = set(data['3'])

    # Build letter-indexed lookup tables for 5-letter words: pos -> char -> set(words)
    # This makes constraint checks O(1) instantaneous!
    fives_by_pos = [{c: [] for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'} for _ in range(5)]
    for w in all_5:
        for i, ch in enumerate(w):
            fives_by_pos[i][ch].append(w)

    # Template with top-left & bottom-right black cells (Standard NYT Mini style)
    # . A A A A   (row 0: 4-letter Across)
    # A A A A A   (row 1: 5-letter Across)
    # A A A A A   (row 2: 5-letter Across)
    # A A A A A   (row 3: 5-letter Across)
    # A A A A .   (row 4: 4-letter Across)
    
    # Down words:
    # Col 0: rows 1..4 (4 letters)
    # Col 1: rows 0..4 (5 letters)
    # Col 2: rows 0..4 (5 letters)
    # Col 3: rows 0..4 (5 letters)
    # Col 4: rows 0..3 (4 letters)

    fours_list = list(all_4)
    # Filter 4-letter words that are in common_5 prefixes or standard vocabulary
    random.shuffle(fours_list)

    # Sample a lively middle 5-letter word
    center_candidates = [w for w in all_5 if w in common_5]
    random.shuffle(center_candidates)

    print("Searching for harmonious 5x5 grid...")
    start_time = time.time()

    # Pre-index 4-letter words
    fours_by_pos = [{c: [] for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'} for _ in range(4)]
    for w in all_4:
        for i, ch in enumerate(w):
            fours_by_pos[i][ch].append(w)

    attempts = 0
    while time.time() - start_time < 10:
        attempts += 1
        # Pick 5-letter word for row 2 (middle)
        w_r2 = random.choice(center_candidates)
        
        # Pick 5-letter word for row 1
        # Pick from words that can cross with down words
        w_r1 = random.choice(center_candidates)
        if w_r1 == w_r2: continue

        w_r3 = random.choice(center_candidates)
        if w_r3 in (w_r1, w_r2): continue

        # Now columns 1, 2, 3 have their letters at indices 1, 2, 3!
        # Col 1: ? w_r1[1] w_r2[1] w_r3[1] ?
        # Find candidates for Col 1, 2, 3
        c1_cands = [w for w in fives_by_pos[1][w_r1[1]] if w[2] == w_r2[1] and w[3] == w_r3[1]]
        if not c1_cands: continue
        
        c2_cands = [w for w in fives_by_pos[1][w_r1[2]] if w[2] == w_r2[2] and w[3] == w_r3[2]]
        if not c2_cands: continue

        c3_cands = [w for w in fives_by_pos[1][w_r1[3]] if w[2] == w_r2[3] and w[3] == w_r3[3]]
        if not c3_cands: continue

        random.shuffle(c1_cands)
        random.shuffle(c2_cands)
        random.shuffle(c3_cands)

        # Try a combination
        found = False
        for down1 in c1_cands[:10]:
            for down2 in c2_cands[:10]:
                for down3 in c3_cands[:10]:
                    if len({down1, down2, down3, w_r1, w_r2, w_r3}) < 6: continue

                    # Now check Row 0: . down1[0] down2[0] down3[0] ?
                    # Needs a 4-letter word starting with down1[0], down2[0], down3[0]
                    prefix_r0 = down1[0] + down2[0] + down3[0]
                    r0_cands = [w for w in fours_by_pos[0][prefix_r0[0]] if w[1] == prefix_r0[1] and w[2] == prefix_r0[2]]
                    if not r0_cands: continue

                    # Check Row 4: down1[4] down2[4] down3[4] ? .
                    # Needs a 4-letter word starting with down1[4], down2[4], down3[4]
                    prefix_r4 = down1[4] + down2[4] + down3[4]
                    r4_cands = [w for w in fours_by_pos[0][prefix_r4[0]] if w[1] == prefix_r4[1] and w[2] == prefix_r4[2]]
                    if not r4_cands: continue

                    for w_r0 in r0_cands[:5]:
                        for w_r4 in r4_cands[:5]:
                            # Col 0 is 4 letters: w_r1[0], w_r2[0], w_r3[0], w_r4[0]
                            down0 = w_r1[0] + w_r2[0] + w_r3[0] + w_r4[0]
                            if down0 not in all_4: continue

                            # Col 4 is 4 letters: w_r0[3], w_r1[4], w_r2[4], w_r3[4]
                            down4 = w_r0[3] + w_r1[4] + w_r2[4] + w_r3[4]
                            if down4 not in all_4: continue

                            all_puzzle_words = [w_r0, w_r1, w_r2, w_r3, w_r4, down0, down1, down2, down3, down4]
                            if len(set(all_puzzle_words)) == 10:
                                grid = [
                                    ['.', w_r0[0], w_r0[1], w_r0[2], w_r0[3]],
                                    list(w_r1),
                                    list(w_r2),
                                    list(w_r3),
                                    [w_r4[0], w_r4[1], w_r4[2], w_r4[3], '.']
                                ]
                                print(f"Found solution in {attempts} attempts ({time.time() - start_time:.2f}s)!")
                                return grid, all_puzzle_words

    print("No solution found in budget.")
    return None, None

if __name__ == '__main__':
    grid, words = generate_5x5_mini()
    if grid:
        print("\n--- GENERATED 5x5 MINI GRID ---")
        for row in grid:
            print("  " + " ".join(row))
        print("\nAcross & Down Words:")
        print("Across:", words[:5])
        print("Down:  ", words[5:])
