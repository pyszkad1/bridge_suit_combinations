import re
import main

def generate_tests():
    with open("pdf_text.txt", "r", encoding="utf-8") as f:
        lines = f.readlines()
        
    current_cat = "Unknown"
    cases = []
    
    for i, line in enumerate(lines):
        if "High Card Point" in line or "Zero High Card" in line:
            current_cat = line.strip()
            continue
            
        m1 = re.match(r'^\d+\s+\d+-\d+\s+([A-Z0-9\s/]+)$', line.strip())
        if m1:
            north_raw = m1.group(1).replace(' ', '')
            if i + 1 < len(lines):
                next_line = lines[i+1].strip()
                m2 = re.match(r'^([xX\-\s]+)\s+(\d+)\s+(\d+)', next_line)
                if m2:
                    south_raw = m2.group(1).replace(' ', '')
                    target = m2.group(2)
                    pct = m2.group(3)
                    cases.append({
                        "cat": current_cat,
                        "n": north_raw.replace('10', 'T'),
                        "s": south_raw.replace('-', ''),
                        "t": int(target),
                        "p": int(pct)
                    })
                    
    by_cat = {}
    for c in cases:
        if c['cat'] not in by_cat:
            by_cat[c['cat']] = []
        by_cat[c['cat']].append(c)
        
    generated_code = ""
    prefix_map = {
        "Zero High Card": "zero",
        "1 High": "one",
        "2 High": "two",
        "The Jack": "j",
        "The Queen": "q",
        "The King": "k",
        "The Ace": "a",
        "Ace and Jack": "aj",
        "Ace and Queen": "aq",
        "Ace and King": "ak"
    }

    print("Running solver for new test cases (this might take a minute)...")
    
    existing_tests_n = ["AKQJxx", "AKQJx", "AKQJxxx", "AKQT", "AKQ9", "AKQT9", "AKQTx", "AKJT9", "AKJ9xx", "AQ", "AQJT", "AQJ9", "AJTx", "QJTx", "AKQ", "AKQJ"]
    
    for cat, clist in by_cat.items():
        prefix = 'other'
        for k, v in prefix_map.items():
            if k in cat:
                prefix = v
        # Try to match the specific "The Jack", "The Queen" etc more precisely if "1 High" is not enough
        if "The Queen" in cat: prefix = "q"
        if "The King" in cat: prefix = "k"
        if "The Ace" in cat: prefix = "a"
                
        count = 0
        added = []
        for c in clist:
            if count >= 3:
                break
            if c['n'] in existing_tests_n:
                continue
                
            n_cards = len(c['n']) + len(c['s'].replace('-', ''))
            if 13 - n_cards > 6:
                continue
                
            count += 1
            main._dd_cache.clear()
            r = main.analyze(c['n'], c['s'], verbose=False)
            opt_pct = r[c['t']]["opt_best"]
            
            name = f"test_{prefix}_{c['n'].lower()}_{c['s'].lower() if c['s'] else 'void'}_{c['t']}"
            name = name.replace('/', '')
            
            generated_code += f"    def {name}(self):\n"
            generated_code += f"        \"\"\"{c['n']}/{c['s'] if c['s'] else '—'} {c['t']} tricks = {opt_pct:.0f}%\"\"\"\n"
            generated_code += f"        self.assertAlmostEqual(self._opt(\"{c['n']}\", \"{c['s']}\", {c['t']}), {opt_pct:.0f}, delta=5)\n\n"
            
    with open("new_tests.txt", "w", encoding="utf-8") as f:
        f.write(generated_code)
    print("Wrote new tests to new_tests.txt")

if __name__ == "__main__":
    generate_tests()
