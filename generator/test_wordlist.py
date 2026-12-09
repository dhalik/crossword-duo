import urllib.request
import re

# Download Peter Broda / SCOWL common English words (scored 50+ / common words)
url = "https://raw.githubusercontent.com/raun/Crossword/master/words.txt"
try:
    with urllib.request.urlopen(url) as response:
        words = [w.strip().upper() for w in response.read().decode('utf-8').splitlines()]
    five_letter = [w for w in words if len(w) == 5 and re.match(r'^[A-Z]+$', w)]
    print(f"Loaded {len(five_letter)} 5-letter candidate words.")
except Exception as e:
    print("Error:", e)
