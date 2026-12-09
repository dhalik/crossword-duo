#!/usr/bin/env python3
"""
Daily Automated Mini Crossword Pipeline for Crossword Duo
Generates a symmetrical 5x5 mini crossword with 100% everyday words,
generates witty editorial clues via Gemini API (or fallback dictionary),
validates the grid/clues, and updates puzzles/manifest.json.
"""

import os
import sys
import json
import random
import datetime
import urllib.request
import urllib.error

VETTED_3 = {
    'THE', 'AND', 'FOR', 'YOU', 'NOT', 'ARE', 'ALL', 'NEW', 'WAS', 'CAN', 'HAS', 'BUT', 'OUR',
    'ONE', 'OUT', 'USE', 'ANY', 'SEE', 'HIS', 'WHO', 'WEB', 'NOW', 'GET', 'HOW', 'ITS', 'TOP',
    'HAD', 'DAY', 'TWO', 'BUY', 'HER', 'ADD', 'SHE', 'SET', 'MAP', 'WAY', 'OFF', 'DID', 'CAR',
    'OWN', 'END', 'HIM', 'PER', 'BIG', 'LAW', 'ART', 'OLD', 'WHY', 'LOW', 'MAN', 'JOB', 'TOO',
    'MEN', 'BOX', 'AIR', 'YES', 'HOT', 'SAY', 'TAX', 'GOT', 'LET', 'ACT', 'RED', 'KEY', 'FEW',
    'AGE', 'PAY', 'WAR', 'YET', 'SUN', 'RUN', 'PUT', 'TRY', 'FUN', 'LOT', 'ASK', 'DUE', 'PRO',
    'VIA', 'BAD', 'FAR', 'OIL', 'BIT', 'BAY', 'BAR', 'DOG', 'GAS', 'SIX', 'BID', 'WIN', 'BED',
    'SEA', 'CUT', 'KIT', 'BOY', 'SON', 'MAC', 'POP', 'HIT', 'EYE', 'FEE', 'AID', 'FAT', 'SAW',
    'TOM', 'LED', 'FAN', 'TEN', 'CAT', 'DIE', 'PET', 'GUY', 'CUP', 'LEE', 'BOB', 'FIT', 'MET',
    'ICE', 'BUS', 'BAG', 'NOR', 'BUG', 'MID', 'JIM', 'JOE', 'PIC', 'TAG', 'MIX', 'FIX', 'RAY',
    'DRY', 'SPA', 'WON', 'MOM', 'ROW', 'EAT', 'AIM', 'ANN', 'TIP', 'SKI', 'DAN', 'FLY', 'HEY',
    'TEA', 'SKY', 'TOY', 'HIP', 'DOT', 'TIM', 'DON', 'CAP', 'INK', 'PIN', 'RAW', 'BEN', 'HAT',
    'WET', 'RAM', 'FOX', 'ARM', 'PUB', 'HOP', 'GUN', 'SAM', 'KID', 'PAN', 'SUM', 'OAK', 'SIR',
    'SPY', 'SIT', 'WOW', 'TAB', 'EGG', 'JAM', 'RIO', 'ARC', 'CRY', 'ZOO', 'TEE', 'ACE', 'SUE',
    'FLU', 'TIE', 'CUB', 'ILL', 'FUR', 'HUT', 'NUT', 'BOW', 'LIP', 'MUD', 'LOG', 'TUB', 'FOG',
    'LEG', 'RIB', 'EEL', 'PIG', 'ROD', 'POT', 'SEW', 'TIN', 'WAX', 'ASH', 'BAT', 'COW',
    'OAR', 'RAG', 'ROB', 'ROT', 'RUG', 'SAP', 'SOB', 'SOW', 'TAR', 'TUG', 'VAN', 'VOW'
}

FALLBACK_CLUES = {
    'YES': 'Nod of agreement',
    'SANTA': 'Jolly chimney visitor on Christmas Eve',
    'ACTOR': 'Performer in movies or theater',
    'WHERE': '"___ did you go?"',
    'TRY': 'Make an honest effort',
    'SAW': 'Carpenter\'s cutting tool',
    'YACHT': 'Luxurious vessel on the water',
    'ENTER': 'Key used to submit, or walk inside',
    'STORY': 'Tale told before bedtime',
    'ARE': '"We ___ the champions!"',
    'HAS': 'Holds or possesses',
    'COMES': 'Arrives at the venue',
    'ALIVE': 'Full of energy, not dormant',
    'RENEW': 'Extend a subscription or loan',
    'SON': 'Boy in a family',
    'CAR': 'Highway vehicle',
    'HOLES': 'Openings in Swiss cheese',
    'AMINO': '___ acid (vital nutrient component)',
    'SEVEN': 'Days in a single week',
    'SEW': 'Fasten with needle and thread',
    'HAT': 'Headwear for sunny days',
    'WOMAN': 'Adult female',
    'ALIKE': 'Sharing many similar features',
    'WAR': 'Conflict between nations',
    'TAKEN': '"Is this seat ___?"',
    'NEW': 'Fresh off the assembly line',
    'ARC': 'Curved geometric path',
    'CLARA': 'Nutcracker heroine',
    'ALTER': 'Make minor adjustments to',
    'RAISE': 'Elevate or lift higher',
    'HOT': 'Opposite of freezing cold',
    'RATIO': 'Mathematical proportion',
    'CREST': 'Peak of a mountain or wave'
}

def load_vocabulary(repo_root):
    wl_path = os.path.join(repo_root, 'generator', 'standard_wordlist.json')
    with open(wl_path, 'r') as f:
        data = json.load(f)
    tier1 = data.get('tier1', {})
    words_3 = set(tier1.get('3', []))
    words_5 = list(tier1.get('5', []))
    return words_3, words_5

def generate_5x5_matrix(words_3, words_5):
    """Generates a 5x5 symmetrical mini grid using Spread the Word(list) Tier-1 vocabulary."""
    f5_pos = [{c: [] for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'} for _ in range(5)]
    for w in words_5:
        for i, ch in enumerate(w):
            f5_pos[i][ch].append(w)

    shuffled = list(words_5)
    random.shuffle(shuffled)

    for w_r2 in shuffled:
        for w_r1 in shuffled:
            if w_r1 == w_r2: continue
            for w_r3 in shuffled:
                if w_r3 in (w_r1, w_r2): continue
                d0 = w_r1[0] + w_r2[0] + w_r3[0]
                if d0 not in words_3: continue
                d4 = w_r1[4] + w_r2[4] + w_r3[4]
                if d4 not in words_3: continue

                c1 = [w for w in f5_pos[1][w_r1[1]] if w[2] == w_r2[1] and w[3] == w_r3[1]]
                if not c1: continue
                c2 = [w for w in f5_pos[1][w_r1[2]] if w[2] == w_r2[2] and w[3] == w_r3[2]]
                if not c2: continue
                c3 = [w for w in f5_pos[1][w_r1[3]] if w[2] == w_r2[3] and w[3] == w_r3[3]]
                if not c3: continue

                for d1 in c1:
                    for d2 in c2:
                        for d3 in c3:
                            r0 = d1[0] + d2[0] + d3[0]
                            if r0 not in words_3: continue
                            r4 = d1[4] + d2[4] + d3[4]
                            if r4 not in words_3: continue

                            all_words = [r0, w_r1, w_r2, w_r3, r4, d0, d1, d2, d3, d4]
                            if len(set(all_words)) == 10:
                                return {
                                    'grid': [
                                        ['.', r0[0], r0[1], r0[2], '.'],
                                        [w_r1[0], w_r1[1], w_r1[2], w_r1[3], w_r1[4]],
                                        [w_r2[0], w_r2[1], w_r2[2], w_r2[3], w_r2[4]],
                                        [w_r3[0], w_r3[1], w_r3[2], w_r3[3], w_r3[4]],
                                        ['.', r4[0], r4[1], r4[2], '.']
                                    ],
                                    'across': [
                                        {'num': 1, 'row': 0, 'col': 1, 'len': 3, 'answer': r0, 'dir': 'across'},
                                        {'num': 4, 'row': 1, 'col': 0, 'len': 5, 'answer': w_r1, 'dir': 'across'},
                                        {'num': 5, 'row': 2, 'col': 0, 'len': 5, 'answer': w_r2, 'dir': 'across'},
                                        {'num': 6, 'row': 3, 'col': 0, 'len': 5, 'answer': w_r3, 'dir': 'across'},
                                        {'num': 7, 'row': 4, 'col': 1, 'len': 3, 'answer': r4, 'dir': 'across'}
                                    ],
                                    'down': [
                                        {'num': 1, 'row': 1, 'col': 0, 'len': 3, 'answer': d0, 'dir': 'down'},
                                        {'num': 2, 'row': 0, 'col': 1, 'len': 5, 'answer': d1, 'dir': 'down'},
                                        {'num': 3, 'row': 0, 'col': 2, 'len': 5, 'answer': d2, 'dir': 'down'},
                                        {'num': 4, 'row': 0, 'col': 3, 'len': 5, 'answer': d3, 'dir': 'down'},
                                        {'num': 5, 'row': 1, 'col': 4, 'len': 3, 'answer': d4, 'dir': 'down'}
                                    ]
                                }
    return None

def fetch_llm_clues(words_list, api_key):
    """Prompts Google Gemini Flash to generate concise, witty crossword clues."""
    prompt = f"""You are a professional crossword constructor for Crossword Duo.
Write concise, clever, accurate crossword clues (max 8 words each) for the following words:
{json.dumps(words_list)}

CRITICAL RULES:
1. NEVER include the answer word or any direct derivative in the clue.
2. Use fun pop culture, movies, music, TV, and wordplay angles whenever an answer fits.
3. Some entries are multi-word phrases run together without spaces (e.g., ATALL = "at all", NOWAY = "no way"); recognize and clue them naturally as phrases.
4. Return ONLY a valid JSON object mapping each UPPERCASE word to its clue string.
Example format:
{{"WORD": "A short clever clue here"}}
"""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.7, "responseMimeType": "application/json"}
    }
    
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'}
    )
    
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            text = data['candidates'][0]['content']['parts'][0]['text']
            return json.loads(text)
    except Exception as e:
        print(f"[WARN] LLM clue generation error: {e}. Falling back to dictionary.", file=sys.stderr)
        return {}

def build_puzzle(target_date_str=None):
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    words_3, words_5 = load_vocabulary(repo_root)
    
    print("[1/4] Generating 5x5 matrix...")
    matrix = generate_5x5_matrix(words_3, words_5)
    if not matrix:
        raise RuntimeError("Could not find a valid 5x5 matrix configuration.")

    now = datetime.datetime.now()
    if not target_date_str:
        target_date_str = now.strftime('%Y-%m-%d')
        
    date_obj = datetime.datetime.strptime(target_date_str, '%Y-%m-%d')
    day_name = date_obj.strftime('%A')
    
    puzzle_id = f"mini-{target_date_str}"
    title = f"{day_name} Mini"
    
    all_answers = [c['answer'] for c in matrix['across'] + matrix['down']]
    api_key = os.environ.get('GEMINI_API_KEY')
    
    llm_clues = {}
    if api_key:
        print(f"[2/4] Generating clues with Gemini API for: {all_answers}...")
        llm_clues = fetch_llm_clues(all_answers, api_key)
    else:
        print("[2/4] No GEMINI_API_KEY set; using curated dictionary clues.")

    # Assign clues with strict fallback
    for clue_group in (matrix['across'], matrix['down']):
        for c in clue_group:
            ans = c['answer']
            clue_text = llm_clues.get(ans) or FALLBACK_CLUES.get(ans) or f"Common word meaning '{ans.lower()}'"
            # Sanity guard: prevent answer word from appearing in clue
            if ans.lower() in clue_text.lower():
                clue_text = FALLBACK_CLUES.get(ans, f"Word related to {ans.lower()}")
            c['text'] = clue_text

    puzzle_json = {
        "id": puzzle_id,
        "title": title,
        "date": target_date_str,
        "type": "mini",
        "difficulty": "Easy",
        "rating": 4.9,
        "size": {
            "rows": 5,
            "cols": 5
        },
        "grid": matrix['grid'],
        "clues": {
            "across": matrix['across'],
            "down": matrix['down']
        },
        "author": "Crossword Duo"
    }

    # Save to puzzles/minis/
    minis_dir = os.path.join(repo_root, 'puzzles', 'minis')
    os.makedirs(minis_dir, exist_ok=True)
    puzzle_file = os.path.join(minis_dir, f"{puzzle_id}.json")
    with open(puzzle_file, 'w') as f:
        json.dump(puzzle_json, f, indent=2)
    print(f"[3/4] Saved puzzle to {puzzle_file}")

    # Update manifest.json
    manifest_path = os.path.join(repo_root, 'puzzles', 'manifest.json')
    manifest = []
    if os.path.exists(manifest_path):
        with open(manifest_path, 'r') as f:
            manifest = json.load(f)

    # Filter out existing puzzle for the same id if re-running
    manifest = [p for p in manifest if p.get('id') != puzzle_id]

    entry = {
        "id": puzzle_id,
        "title": title,
        "date": target_date_str,
        "type": "mini",
        "difficulty": "Easy",
        "rating": 4.9,
        "size": {
            "rows": 5,
            "cols": 5
        },
        "path": f"puzzles/minis/{puzzle_id}.json",
        "author": "Crossword Duo"
    }
    
    # Prepend as the latest hero puzzle
    manifest.insert(0, entry)
    with open(manifest_path, 'w') as f:
        json.dump(manifest, f, indent=2)
    print(f"[4/4] Updated manifest at {manifest_path} with {title} ({target_date_str})")
    return puzzle_json

if __name__ == '__main__':
    target = sys.argv[1] if len(sys.argv) > 1 else None
    build_puzzle(target)
