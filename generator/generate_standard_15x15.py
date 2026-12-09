#!/usr/bin/env python3
"""
15x15 Standard Crossword Generator for Crossword Duo

Pipeline:
  1. Select a 180-degree symmetric 15x15 template & identify long theme slots.
  2. (Optional, with GEMINI_API_KEY) Prompt Gemini to brainstorm a theme title
     and exact-length seed entries for the long theme slots.
  3. Run a Constraint Satisfaction (CSP) backtracking solver with:
       - Minimum Remaining Values (MRV) slot selection
       - O(1) bitmask/set-intersection candidate filtering
       - Forward checking (instant backtrack on dead ends)
       - Common-word prioritization for clean, everyday fill
  4. (With GEMINI_API_KEY) Batch-generate witty editorial clues via Gemini.
  5. Export standard Crossword Duo JSON and optionally update puzzles/manifest.json.
"""

import argparse
import datetime
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request


# Built-in fallback themes for offline / no-API-key runs
FALLBACK_THEMES = {
    (15, 15): [
        {
            "title": "Double Feature",
            "entries": ["WINWINSITUATION", "ALLORNOTHINGBET"],
            "clues": {}
        },
        {
            "title": "Around the World",
            "entries": ["INTERNATIONALTY", "TRANSCONTINENTA"],
            "clues": {}
        },
    ],
    (13, 13): [
        {
            "title": "Lucky Thirteen",
            "entries": ["ENTERTAINMENT", "EXTRAORDINARY"],
            "clues": {
                "ENTERTAINMENT": "Movies, music, and theater, collectively",
                "EXTRAORDINARY": "Far beyond the usual",
            },
        },
        {
            "title": "Big Picture",
            "entries": ["INTERNATIONAL", "COMMUNICATION"],
            "clues": {
                "INTERNATIONAL": "Spanning multiple countries",
                "COMMUNICATION": "Key to any good relationship",
            },
        },
    ],
}


def load_wordlist(repo_root):
    path = os.path.join(repo_root, "generator", "standard_wordlist.json")
    with open(path, "r") as f:
        data = json.load(f)
    all_by_len = {int(k): v for k, v in data["all"].items()}
    tier1_by_len = {int(k): set(v) for k, v in data.get("tier1", data.get("common", {})).items()}
    tier2_by_len = {int(k): set(v) for k, v in data.get("tier2", {}).items()}
    return all_by_len, tier1_by_len, tier2_by_len


def load_templates(repo_root):
    path = os.path.join(repo_root, "generator", "standard_templates.json")
    with open(path, "r") as f:
        return json.load(f)


def extract_slots(black_cells, rows=15, cols=15):
    """Extract all Across and Down slots (len >= 3) and standard crossword numbers."""
    bset = set((r, c) for r, c in black_cells)
    slots = []
    cell_nums = {}
    num = 1

    for r in range(rows):
        for c in range(cols):
            if (r, c) in bset:
                continue
            starts_across = (c == 0 or (r, c - 1) in bset) and (c + 1 < cols and (r, c + 1) not in bset)
            starts_down = (r == 0 or (r - 1, c) in bset) and (r + 1 < rows and (r + 1, c) not in bset)
            if starts_across or starts_down:
                cell_nums[(r, c)] = num
                if starts_across:
                    cells = []
                    cc = c
                    while cc < cols and (r, cc) not in bset:
                        cells.append((r, cc))
                        cc += 1
                    if len(cells) >= 3:
                        slots.append({
                            "id": f"{num}A",
                            "num": num,
                            "dir": "across",
                            "row": r,
                            "col": c,
                            "len": len(cells),
                            "cells": cells,
                        })
                if starts_down:
                    cells = []
                    rr = r
                    while rr < rows and (rr, c) not in bset:
                        cells.append((rr, c))
                        rr += 1
                    if len(cells) >= 3:
                        slots.append({
                            "id": f"{num}D",
                            "num": num,
                            "dir": "down",
                            "row": r,
                            "col": c,
                            "len": len(cells),
                            "cells": cells,
                        })
                num += 1
    return slots


def gemini_json_request(prompt, api_key, timeout=30):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.8,
            "responseMimeType": "application/json",
            "thinkingConfig": {"thinkingBudget": 0},
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(text)


def brainstorm_theme_pool_with_gemini(api_key, valid_by_len=None):
    """Ask Gemini to brainstorm a fresh theme + 26 cohesive entries, strictly validated against Spread the Word(list)."""
    if not api_key:
        return None
    prompt = """You are a witty, modern crossword constructor for Crossword Duo (think NYT Wednesday / Puzzmo).
Propose a fresh, clever 15x15 crossword theme with a catchy title.
Draw from pop culture, movies, music, TV, modern idioms, food, travel, or clever wordplay/puns!

Brainstorm a pool of cohesive theme entries (real, everyday words or lively multi-word phrases, spaces removed, A-Z only) in these exact buckets:
- 10 entries that are 15 letters long
- 10 entries that are 8 letters long
- 6 entries that are 13 letters long

CRITICAL: NEVER pad or clip/truncate a word or phrase to hit the letter count. Every entry must be 100% real, complete, and spelled properly!

Return ONLY valid JSON in this exact format:
{
  "title": "Short Catchy Puzzle Title",
  "candidates": [
    {"entry": "REALPHRASEONE", "clue": "Clever themed clue (max 10 words)"},
    {"entry": "REALPHRASETWO", "clue": "Clever themed clue (max 10 words)"}
  ]
}
"""
    valid_sets = {l: set(ws) for l, ws in (valid_by_len or {}).items()}
    for attempt in range(2):
        try:
            res = gemini_json_request(prompt, api_key, timeout=90)
            raw_cands = res.get("candidates", [])
            by_len = {}
            for item in raw_cands:
                e = re.sub(r"[^A-Z]", "", str(item.get("entry", "")).upper())
                clue = str(item.get("clue", "")).strip()
                if not e or not (8 <= len(e) <= 15):
                    continue
                # Strict dictionary check: must be a real, complete entry in Spread the Word(list)
                if valid_sets and e not in valid_sets.get(len(e), set()):
                    continue
                by_len.setdefault(len(e), []).append((e, clue))
            if any(len(v) >= 2 for v in by_len.values()):
                return {"title": res.get("title", "Crossword Duo Standard"), "by_len": by_len}
            print(f"[WARN] Gemini theme pool attempt {attempt + 1} had no verified pairs after dictionary check", file=sys.stderr)
        except Exception as e:
            print(f"[WARN] Gemini theme pool brainstorm attempt {attempt + 1} failed: {e}", file=sys.stderr)
    return None


def match_pool_to_lengths(pool_data, slot_lengths):
    """Greedily match a brainstormed pool to exact slot_lengths without duplicates."""
    if not pool_data or not slot_lengths:
        return None
    by_len = pool_data.get("by_len", {})
    used = set()
    matched_entries = []
    matched_clues = {}
    for target_l in slot_lengths:
        cands = [x for x in by_len.get(target_l, []) if x[0] not in used]
        if not cands:
            return None
        chosen_e, chosen_c = random.choice(cands)
        used.add(chosen_e)
        matched_entries.append(chosen_e)
        if chosen_c:
            matched_clues[chosen_e] = chosen_c
    return {
        "title": pool_data["title"],
        "entries": matched_entries,
        "clues": matched_clues,
    }


def generate_theme_with_gemini(slot_lengths, api_key):
    """Ask Gemini to brainstorm a rich pool of theme entries, then let Python match exact slot lengths."""
    if not api_key or not slot_lengths:
        return None
    unique_lens = sorted(set(slot_lengths))
    lengths_desc = ", ".join(str(l) for l in slot_lengths)
    prompt = f"""You are a witty, modern crossword constructor for Crossword Duo (think NYT Wednesday / Puzzmo).
Propose a fresh, clever 15x15 crossword theme with a catchy title.
Draw from pop culture, movies, music, TV, modern idioms, food, travel, or clever wordplay/puns!

To make sure we have exact fits for our grid slots (target lengths: [{lengths_desc}]), brainstorm a pool of 16 cohesive theme entries (real, everyday words or lively multi-word phrases, spaces removed, A-Z only) aiming for lengths in {unique_lens}.
CRITICAL: NEVER pad a word or phrase with extra dummy letters (like trailing X, Z, or Q). Every entry must be 100% real and natural!

Return ONLY valid JSON in this exact format:
{{
  "title": "Short Catchy Puzzle Title",
  "candidates": [
    {{"entry": "REALPHRASEONE", "clue": "Clever themed clue (max 10 words)"}},
    {{"entry": "REALPHRASETWO", "clue": "Clever themed clue (max 10 words)"}}
  ]
}}
"""
    for attempt in range(2):
        try:
            res = gemini_json_request(prompt, api_key, timeout=90)
            raw_cands = res.get("candidates", [])
            by_len = {}
            for item in raw_cands:
                e = re.sub(r"[^A-Z]", "", str(item.get("entry", "")).upper())
                clue = str(item.get("clue", "")).strip()
                if not e or len(e) < 8:
                    continue
                if e.endswith(("X", "Q")) and not e.endswith(("BOX", "FOX", "TAX", "MAX", "SIX", "MIX", "FIX", "WAX", "HEX", "VEX", "PIX", "TUX", "LUX", "SOX", "LOX", "REMIX", "MATRIX", "NETFLIX", "PHOENIX", "COMPLEX", "CLIMAX", "PARADOX", "SANDBOX", "JUKEBOX", "TOOLBOX", "MAILBOX", "CHATBOX", "BEATBOX")):
                    continue
                by_len.setdefault(len(e), []).append((e, clue))

            used = set()
            matched_entries = []
            matched_clues = {}
            ok = True
            for target_l in slot_lengths:
                pool = [x for x in by_len.get(target_l, []) if x[0] not in used]
                if not pool:
                    ok = False
                    break
                chosen_e, chosen_c = random.choice(pool)
                used.add(chosen_e)
                matched_entries.append(chosen_e)
                if chosen_c:
                    matched_clues[chosen_e] = chosen_c

            if ok:
                return {
                    "title": res.get("title", "Crossword Duo Standard"),
                    "entries": matched_entries,
                    "clues": matched_clues,
                }
            got_lens = sorted(by_len.keys())
            print(f"[WARN] Gemini theme pool attempt {attempt + 1} missed lengths {slot_lengths} (got {got_lens})", file=sys.stderr)
        except Exception as e:
            print(f"[WARN] Gemini theme generation attempt {attempt + 1} failed: {e}", file=sys.stderr)
    return None


class CrosswordCSPSolver:
    """
    Fast 15x15 CSP solver using:
      - Pre-indexed (length, pos, letter) -> set of word indices
      - MRV (Minimum Remaining Values) + Degree tie-breaking
      - Forward checking on crossing slots
      - Common-word prioritization with randomized tie-breaking
    """

    def __init__(self, slots, all_by_len, tier1_by_len, tier2_by_len, seed_assignments=None, time_limit=15.0, max_tier3=12):
        self.slots = slots
        self.num_slots = len(slots)
        self.time_limit = time_limit
        self.max_tier3 = max_tier3
        self.seed_assignments = seed_assignments or {}  # slot_idx -> word

        # Build 3-tier scored word tables per required length:
        # Tier 1 (everyday + pop culture) -> Tier 2 (top 20k) -> Tier 3 (Scrabble fallback, penalized)
        needed_lengths = set(s["len"] for s in slots)
        self.words_by_len = {}
        self.pos_index = {}  # (length, pos, ch) -> set of word indices
        self.tier3_start = {}  # length -> index where obscure tier3 words begin

        for length in needed_lengths:
            t1_set = tier1_by_len.get(length, set())
            t2_set = tier2_by_len.get(length, set())
            all_words = list(all_by_len.get(length, []))
            t1_list = [w for w in all_words if w in t1_set]
            t2_list = [w for w in all_words if w in t2_set and w not in t1_set]
            t3_list = [w for w in all_words if w not in t1_set and w not in t2_set]
            random.shuffle(t1_list)
            random.shuffle(t2_list)
            random.shuffle(t3_list)
            ordered = t1_list + t2_list + t3_list

            # Ensure any seed word of this length is in the table
            seed_offset = 0
            for s_idx, w in self.seed_assignments.items():
                if len(w) == length and w not in ordered:
                    ordered.insert(0, w)
                    seed_offset += 1

            self.words_by_len[length] = ordered
            self.tier3_start[length] = seed_offset + len(t1_list) + len(t2_list)

            # Build (length, pos, ch) -> set of indices
            for pos in range(length):
                buckets = {ch: set() for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"}
                for idx, w in enumerate(ordered):
                    buckets[w[pos]].add(idx)
                for ch, s in buckets.items():
                    self.pos_index[(length, pos, ch)] = s

        # Precompute crossings between slots:
        # crossings[i] = list of (pos_in_i, other_slot_j, pos_in_j)
        cell_to_slots = {}
        for i, s in enumerate(slots):
            for pos, cell in enumerate(s["cells"]):
                cell_to_slots.setdefault(cell, []).append((i, pos))

        self.crossings = [[] for _ in range(self.num_slots)]
        for cell, entries in cell_to_slots.items():
            if len(entries) == 2:
                (i, pi), (j, pj) = entries
                self.crossings[i].append((pi, j, pj))
                self.crossings[j].append((pj, i, pi))

    def get_candidates(self, slot_idx, grid):
        slot = self.slots[slot_idx]
        length = slot["len"]
        cand = None
        for pos, (r, c) in enumerate(slot["cells"]):
            ch = grid[r][c]
            if ch != "":
                bucket = self.pos_index[(length, pos, ch)]
                if cand is None:
                    cand = bucket.copy()
                else:
                    cand &= bucket
                if not cand:
                    return set()
        if cand is None:
            return set(range(len(self.words_by_len[length])))
        return cand

    def solve(self):
        grid = [["" for _ in range(15)] for _ in range(15)]
        assigned = [None] * self.num_slots
        used_words = set()

        # Apply seed assignments
        for s_idx, word in self.seed_assignments.items():
            slot = self.slots[s_idx]
            if len(word) != slot["len"]:
                return None
            for (r, c), ch in zip(slot["cells"], word):
                if grid[r][c] not in ("", ch):
                    return None
                grid[r][c] = ch
            assigned[s_idx] = word
            used_words.add(word)

        self.start_time = time.time()
        self.nodes = 0
        self.timed_out = False

        if self._backtrack(grid, assigned, used_words, tier3_used=0):
            return grid, assigned
        return None

    def _backtrack(self, grid, assigned, used_words, tier3_used=0):
        self.nodes += 1
        if self.nodes % 200 == 0 and (time.time() - self.start_time) > self.time_limit:
            self.timed_out = True
            return False

        # MRV: find unassigned slot with fewest candidates
        best_slot = -1
        best_cands = None
        best_count = 10**9

        for i in range(self.num_slots):
            if assigned[i] is not None:
                continue
            cands = self.get_candidates(i, grid)
            cnt = len(cands)
            if cnt == 0:
                return False  # Dead end!
            if cnt < best_count:
                best_count = cnt
                best_slot = i
                best_cands = cands
                if cnt == 1:
                    break

        if best_slot == -1 or best_cands is None:
            return True  # All slots filled!

        slot = self.slots[best_slot]
        length = slot["len"]
        word_table = self.words_by_len[length]
        t3_cutoff = self.tier3_start[length]

        # Sort candidates: lower index = Tier 1 (everyday + pop culture) -> Tier 2 (top 20k) -> Tier 3 (Scrabble)
        # Cap branching on wide-open slots for speed
        sorted_cands = sorted(best_cands)
        if len(sorted_cands) > 80:
            sorted_cands = sorted_cands[:80]

        for w_idx in sorted_cands:
            is_t3 = w_idx >= t3_cutoff
            if is_t3 and tier3_used >= self.max_tier3:
                continue
            word = word_table[w_idx]
            if word in used_words:
                continue

            # Place word & track cells we modified
            modified = []
            for (r, c), ch in zip(slot["cells"], word):
                if grid[r][c] == "":
                    grid[r][c] = ch
                    modified.append((r, c))

            # Forward-check immediate crossings
            ok = True
            for pi, other_j, pj in self.crossings[best_slot]:
                if assigned[other_j] is None:
                    if not self.get_candidates(other_j, grid):
                        ok = False
                        break

            if ok:
                assigned[best_slot] = word
                used_words.add(word)
                if self._backtrack(grid, assigned, used_words, tier3_used + (1 if is_t3 else 0)):
                    return True
                assigned[best_slot] = None
                used_words.remove(word)

            # Undo placement
            for r, c in modified:
                grid[r][c] = ""

            if self.timed_out:
                return False

        return False


def generate_clues_with_gemini(answers, theme_title, existing_clues, api_key):
    """Batch-generate witty editorial clues for all non-theme answers."""
    needed = [a for a in answers if a not in existing_clues]
    clues = dict(existing_clues)

    # Process in batches of 40 so responses stay fast and reliable
    batch_size = 40
    for i in range(0, len(needed), batch_size):
        batch = needed[i : i + batch_size]
        prompt = f"""You are a witty crossword editor for Crossword Duo (NYT Wednesday / Puzzmo style) working on a 15x15 puzzle titled "{theme_title}".
Write concise, clever, modern crossword clues (max 9 words each) for these {len(batch)} answers:
{json.dumps(batch)}

RULES:
1. NEVER include the answer word or its root in the clue.
2. Match part of speech and tense (plural answers get plural clues, past tense gets past tense).
3. Use fun pop culture, movies, music, TV, and wordplay angles whenever an answer fits (e.g., MARIO -> "Mushroom Kingdom plumber", ARIA -> "Met highlight").
4. Some entries are multi-word phrases run together without spaces (e.g., ATALL = "at all", INAJAM = "in a jam", NOWAY = "no way", ONICE = "on ice"); recognize and clue them naturally as phrases.
5. Return ONLY a valid JSON object mapping each UPPERCASE answer to its clue string.
"""
        try:
            res = gemini_json_request(prompt, api_key, timeout=45)
            for k, v in res.items():
                clues[k.upper()] = v
        except Exception as e:
            print(f"[WARN] Gemini clue batch {i // batch_size + 1} failed: {e}", file=sys.stderr)
    return clues


def build_standard_puzzle(target_date_str=None, template_name=None, update_manifest=False, max_attempts=6):
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    all_by_len, tier1_by_len, tier2_by_len = load_wordlist(repo_root)
    templates = load_templates(repo_root)

    api_key = os.environ.get("GEMINI_API_KEY")
    theme_data = None

    def get_theme_slots(t):
        sl = extract_slots(t["black_cells"])
        cand = [i for i, s in enumerate(sl) if s["dir"] == "across" and s["len"] >= 8]
        cand.sort(key=lambda i: -sl[i]["len"])
        idxs = sorted(cand[:4])
        return sl, idxs, [sl[i]["len"] for i in idxs]

    if template_name:
        matching = [t for t in templates if t["name"].lower() == template_name.lower()]
        tmpl = matching[0] if matching else random.choice(templates)
        slots, theme_slot_indices, theme_lengths = get_theme_slots(tmpl)
        print(f"[1/4] Selected template '{tmpl['name']}' ({len(slots)} slots, theme slots: {theme_lengths})")
        if theme_slot_indices and api_key:
            print(f"[2/4] Asking Gemini for a theme matching lengths {theme_lengths}...")
            theme_data = generate_theme_with_gemini(theme_lengths, api_key)
    else:
        # Theme-first! Brainstorm 24 cohesive entries, then pick the template whose slots match!
        themed_tmpls = [t for t in templates if t["name"] in ("What a show!", "Fruit Loops", "Ohio")]
        tmpl = None
        slots, theme_slot_indices, theme_lengths = [], [], []
        if api_key:
            print("[1/4] Brainstorming fresh theme pool with Gemini (theme-first)...")
            pool_data = brainstorm_theme_pool_with_gemini(api_key, valid_by_len=all_by_len)
            if pool_data:
                # Prefer 4-slot template first, then 2-slot templates
                ordered = sorted(themed_tmpls, key=lambda t: -len(get_theme_slots(t)[1]))
                for cand_t in ordered:
                    c_slots, c_idxs, c_lens = get_theme_slots(cand_t)
                    matched = match_pool_to_lengths(pool_data, c_lens)
                    if matched:
                        tmpl, slots, theme_slot_indices, theme_lengths = cand_t, c_slots, c_idxs, c_lens
                        theme_data = matched
                        print(f"[2/4] Matched theme '{matched['title']}' to template '{tmpl['name']}' (slots {theme_lengths})!")
                        break
        if tmpl is None:
            tmpl = random.choice(themed_tmpls) if themed_tmpls else random.choice(templates)
            slots, theme_slot_indices, theme_lengths = get_theme_slots(tmpl)
            print(f"[1/4] Selected template '{tmpl['name']}' ({len(slots)} slots, theme slots: {theme_lengths})")

    black_cells = tmpl["black_cells"]
    if not theme_data and tuple(theme_lengths) in FALLBACK_THEMES:
        for cand in FALLBACK_THEMES[tuple(theme_lengths)]:
            if all(len(e) == l for e, l in zip(cand["entries"], theme_lengths)):
                theme_data = cand
                break

    seed_assignments = {}
    theme_title = "Crossword Duo Standard"
    theme_clues = {}

    if theme_data:
        theme_title = theme_data["title"]
        theme_clues = theme_data.get("clues", {})
        for idx, entry in zip(theme_slot_indices, theme_data["entries"]):
            seed_assignments[idx] = entry
        print(f"      Theme: '{theme_title}' -> {theme_data['entries']}")
    else:
        print("[2/4] Running themeless 15x15 generation...")

    # Stage 3: CSP Solve (progressive fallback: all theme seeds -> top 2 longest seeds -> themeless)
    print("[3/4] Running 15x15 CSP solver (MRV + forward checking + 3-tier scoring)...")
    solution = None
    t0 = time.time()
    # Sort seed indices by length descending so fallback keeps the biggest marquee theme entries
    longest_seed_keys = sorted(seed_assignments.keys(), key=lambda i: -slots[i]["len"])
    for attempt in range(1, max_attempts + 1):
        if attempt <= 3:
            seeds = seed_assignments
            t_lim = 15.0
        elif attempt <= 5 and len(longest_seed_keys) > 2:
            seeds = {k: seed_assignments[k] for k in longest_seed_keys[:2]}
            t_lim = 15.0
            if attempt == 4:
                print(f"      Relaxing to top 2 marquee theme entries: {list(seeds.values())}...")
        else:
            seeds = {}
            t_lim = 15.0
            if seed_assignments:
                print("      Seed entries too constrained; retrying themeless...")
                theme_title = "Weekend Themeless"
                theme_clues = {}
        solver = CrosswordCSPSolver(
            slots, all_by_len, tier1_by_len, tier2_by_len,
            seed_assignments=seeds, time_limit=t_lim, max_tier3=999
        )
        res = solver.solve()
        elapsed = time.time() - t0
        if res is not None:
            solution = res
            print(f"      Solved on attempt {attempt} in {elapsed:.2f}s ({solver.nodes} nodes)!")
            break
        print(f"      Attempt {attempt} timed out / backtracked ({solver.nodes} nodes), retrying...")

    if solution is None:
        raise RuntimeError("Failed to fill 15x15 grid within attempt budget.")

    grid, assigned = solution

    # Fill black cells with '.' for JSON grid representation
    bset = set((r, c) for r, c in black_cells)
    final_grid = [
        ["." if (r, c) in bset else grid[r][c] for c in range(15)]
        for r in range(15)
    ]

    # Stage 4: Clues
    all_answers = [assigned[i] for i in range(len(slots))]
    if api_key:
        print(f"[4/4] Generating clues with Gemini for {len(all_answers)} words...")
        clue_map = generate_clues_with_gemini(all_answers, theme_title, theme_clues, api_key)
    else:
        print(f"[4/4] No GEMINI_API_KEY set; using fallback clues for {len(all_answers)} words.")
        clue_map = dict(theme_clues) if isinstance(theme_clues, dict) else {}

    across_clues = []
    down_clues = []
    for i, s in enumerate(slots):
        ans = assigned[i]
        text = clue_map.get(ans) or f"Clue for {ans.lower()} ({s['len']} letters)"
        if ans.lower() in text.lower() and ans not in theme_clues:
            text = f"Crossword entry ({s['len']} letters)"
        entry = {
            "num": s["num"],
            "text": text,
            "row": s["row"],
            "col": s["col"],
            "len": s["len"],
            "dir": s["dir"],
            "answer": ans,
        }
        if s["dir"] == "across":
            across_clues.append(entry)
        else:
            down_clues.append(entry)

    now = datetime.datetime.now()
    date_str = target_date_str or now.strftime("%Y-%m-%d")
    puzzle_id = f"standard-{date_str}"

    puzzle_json = {
        "id": puzzle_id,
        "title": theme_title,
        "author": "Crossword Duo",
        "date": date_str,
        "type": "standard",
        "difficulty": "Medium",
        "size": {"rows": 15, "cols": 15},
        "blackCells": black_cells,
        "grid": final_grid,
        "clues": {
            "across": across_clues,
            "down": down_clues,
        },
    }

    out_dir = os.path.join(repo_root, "puzzles", "standard")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"{puzzle_id}.json")
    with open(out_path, "w") as f:
        json.dump(puzzle_json, f, indent=2)
    print(f"Saved 15x15 puzzle to {out_path}")

    if update_manifest:
        manifest_path = os.path.join(repo_root, "puzzles", "manifest.json")
        manifest = []
        if os.path.exists(manifest_path):
            with open(manifest_path, "r") as f:
                manifest = json.load(f)
        manifest = [p for p in manifest if p.get("id") != puzzle_id]
        manifest.append({
            "id": puzzle_id,
            "title": theme_title,
            "author": "Crossword Duo",
            "date": date_str,
            "type": "standard",
            "difficulty": "Medium",
            "size": {"rows": 15, "cols": 15},
            "path": f"puzzles/standard/{puzzle_id}.json",
        })
        with open(manifest_path, "w") as f:
            json.dump(manifest, f, indent=2)
        print(f"Updated {manifest_path}")

    return puzzle_json


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate a 15x15 Crossword Duo puzzle")
    parser.add_argument("--date", help="Target date YYYY-MM-DD", default=None)
    parser.add_argument("--template", help="Template name (e.g. 'Fruit Loops', 'Ohio')", default=None)
    parser.add_argument("--update-manifest", action="store_true", help="Register puzzle in puzzles/manifest.json")
    args = parser.parse_args()
    build_standard_puzzle(
        target_date_str=args.date,
        template_name=args.template,
        update_manifest=args.update_manifest,
    )
