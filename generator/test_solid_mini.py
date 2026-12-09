import json
import random
import time

def solve_crossword_backtracking():
    # Load vetted words
    with open('/opt/data/crossword-p2p/generator/scored_words.json') as f:
        data = json.load(f)
    with open('/opt/data/crossword-p2p/generator/common_words.json') as f:
        cdata = json.load(f)
    
    # Restrict to real English words that are in everyday common usage
    common = set(data['common'])
    words_5 = [w for w in data['5'] if w in common]
    words_4 = [w for w in data['4'] if w in common]
    
    # Strictly filter 3-letter words: only real vocabulary words
    banned_3 = {'CMS', 'ENT', 'ALT', 'ETC', 'SYS', 'LOG', 'DOC', 'TXT', 'PDF', 'XML', 'VER', 'LEN', 'PTS'}
    words_3 = [w for w in cdata.get('3', []) if w not in banned_3 and w.isalpha()]

    print(f"Pool size: 5-letter={len(words_5)}, 4-letter={len(words_4)}, 3-letter={len(words_3)}")

    # Classic 5x5 layout with 4 corner black blocks:
    # . A A A .   Row 0: 3 letters (cols 1..3)
    # A A A A A   Row 1: 5 letters (cols 0..4)
    # A A A A A   Row 2: 5 letters (cols 0..4)
    # A A A A A   Row 3: 5 letters (cols 0..4)
    # . A A A .   Row 4: 3 letters (cols 1..3)
    
    # Down words:
    # Col 0: 3 letters (rows 1..3)
    # Col 1: 5 letters (rows 0..4)
    # Col 2: 5 letters (rows 0..4)
    # Col 3: 5 letters (rows 0..4)
    # Col 4: 3 letters (rows 1..3)

    # Fast position index for 5-letter words
    f5_pos = [{c: [] for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'} for _ in range(5)]
    for w in words_5:
        for i, ch in enumerate(w):
            f5_pos[i][ch].append(w)

    set_3 = set(words_3)
    set_5 = set(words_5)

    random.shuffle(words_5)

    start = time.time()
    # Try random combinations of Row 1, 2, 3
    for w_r2 in words_5[:200]:
        for w_r1 in words_5[:100]:
            if w_r1 == w_r2: continue
            for w_r3 in words_5[:100]:
                if w_r3 in (w_r1, w_r2): continue

                # Col 0 is 3 letters: w_r1[0] + w_r2[0] + w_r3[0]
                d0 = w_r1[0] + w_r2[0] + w_r3[0]
                if d0 not in set_3: continue

                # Col 4 is 3 letters: w_r1[4] + w_r2[4] + w_r3[4]
                d4 = w_r1[4] + w_r2[4] + w_r3[4]
                if d4 not in set_3: continue

                # Now Col 1, 2, 3 must have words matching (at pos 1, 2, 3)
                c1_cands = [w for w in f5_pos[1][w_r1[1]] if w[2] == w_r2[1] and w[3] == w_r3[1]]
                if not c1_cands: continue

                c2_cands = [w for w in f5_pos[1][w_r1[2]] if w[2] == w_r2[2] and w[3] == w_r3[2]]
                if not c2_cands: continue

                c3_cands = [w for w in f5_pos[1][w_r1[3]] if w[2] == w_r2[3] and w[3] == w_r3[3]]
                if not c3_cands: continue

                for d1 in c1_cands:
                    for d2 in c2_cands:
                        for d3 in c3_cands:
                            # Row 0 is 3 letters: d1[0] + d2[0] + d3[0]
                            r0 = d1[0] + d2[0] + d3[0]
                            if r0 not in set_3: continue

                            # Row 4 is 3 letters: d1[4] + d2[4] + d3[4]
                            r4 = d1[4] + d2[4] + d3[4]
                            if r4 not in set_3: continue

                            all_10 = [r0, w_r1, w_r2, w_r3, r4, d0, d1, d2, d3, d4]
                            if len(set(all_10)) == 10:
                                grid = [
                                    ['.', r0[0], r0[1], r0[2], '.'],
                                    list(w_r1),
                                    list(w_r2),
                                    list(w_r3),
                                    ['.', r4[0], r4[1], r4[2], '.']
                                ]
                                print(f"SOLVED in {time.time() - start:.3f}s!")
                                return grid, all_10

    return None, None

if __name__ == '__main__':
    grid, words = solve_crossword_backtracking()
    if grid:
        for row in grid:
            print("  " + " ".join(row))
        print("\nAcross:")
        print("  1-Across (3):", words[0])
        print("  4-Across (5):", words[1])
        print("  5-Across (5):", words[2])
        print("  6-Across (5):", words[3])
        print("  7-Across (3):", words[4])
        print("\nDown:")
        print("  1-Down (3):  ", words[5])
        print("  2-Down (5):  ", words[6])
        print("  3-Down (5):  ", words[7])
        print("  4-Down (5):  ", words[8])
        print("  5-Down (3):  ", words[9])
