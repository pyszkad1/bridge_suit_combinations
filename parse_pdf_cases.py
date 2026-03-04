import re

def parse_pdf():
    with open("pdf_text.txt", "r", encoding="utf-8") as f:
        lines = f.readlines()
        
    categories = []
    current_cat = "Unknown"
    
    cases = []
    
    for i, line in enumerate(lines):
        if "High Card Point" in line or "Zero High Card" in line:
            current_cat = line.strip()
            continue
            
        # Lines often look like:
        # 1 4-1 A K Q 10 
        # x 4 50 Finesse 10
        # Or:
        # 3 4-2 A K Q 9 
        # x x 4 24 Drop J 10
        
        # Let's just look for lines that start with numbers like "1 4-1 A K"
        m1 = re.match(r'^\d+\s+\d+-\d+\s+([A-Z0-9\s/]+)$', line.strip())
        if m1:
            north_raw = m1.group(1).replace(' ', '')
            
            # The next line usually has south, target, and percent
            if i + 1 < len(lines):
                next_line = lines[i+1].strip()
                # e.g., "x 4 50 Finesse 10" or "x x 4 24 Drop"
                m2 = re.match(r'^([xX\-\s]+)\s+(\d+)\s+(\d+)', next_line)
                if m2:
                    south_raw = m2.group(1).replace(' ', '')
                    target = m2.group(2)
                    pct = m2.group(3)
                    
                    cases.append({
                        "cat": current_cat,
                        "n": north_raw.replace('10', 'T'),
                        "s": south_raw.replace('-', ''),
                        "t": target,
                        "p": pct
                    })
                    
    print(f"Extracted {len(cases)} cases total.")
    
    # Print 2 from each category
    by_cat = {}
    for c in cases:
        if c['cat'] not in by_cat:
            by_cat[c['cat']] = []
        by_cat[c['cat']].append(c)
        
    for cat, clist in by_cat.items():
        print(f"\n--- {cat} ---")
        for c in clist[:3]:
            print(f"{c['n']} / {c['s']} for {c['t']} tricks -> {c['p']}%")
            
parse_pdf()
