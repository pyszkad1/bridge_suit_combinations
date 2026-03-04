import re
import sys

def normalize(s):
    return s.replace(' ', '').replace('10', 'T').upper()

with open("pdf_text.txt", "r", encoding="utf-8") as f:
    text = f.read()

cases_to_check = [
    ("AKQJxx", ""),
    ("AKQJxx", "x"),
    ("AKQJx", "x"),
    ("AKQJxxx", ""),
    ("AKQJx", "xx"),
    ("AKQT", "x"),
    ("AKQ9", "x"),
    ("AKQ9", "xx"),
    ("AKQT9", "x"),
    ("AKQTx", "x"),
    ("AKJT9", "xx"),
    ("AKJ9xx", "x"),
    ("AQ", "xx"),
    ("AQJT", "xxx"),
    ("AQJ9", "xxxx"),
    ("AJTx", "Qxx"),
    ("QJTx", "Axx"),
    ("AKQ", "xxx"),
    ("AKQJ", "xxxx"),
]

norm_text = text.replace(' ', '').replace('\t', '').replace('10', 'T').upper()
lines = norm_text.split('\n')
# join lines so things that wrap are close
norm_text = "".join(lines)

print("Checking cases with tight bounds:")
for n_orig, s_orig in cases_to_check:
    n = normalize(n_orig)
    s = normalize(s_orig)
    
    # regex: N followed by at most 10 characters (like numbers, percentages), then S
    n_reg = "".join([c + ".{0,2}" for c in n])
    s_reg = "".join([c + ".{0,2}" for c in s]) if s else ''
    
    if s == '':
        pattern = n_reg + ".*?(?:-|BLANK|VOID)"
        # actually if s is void, the pdf might literally just have nothing or a dash
        # let's just look for n_reg
        pattern = n_reg
    else:
        pattern = n_reg + ".{0,15}" + s_reg
        pattern_rev = s_reg + ".{0,15}" + n_reg
        
    match1 = re.search(pattern, norm_text)
    match2 = re.search(pattern_rev, norm_text) if s else None
    
    if match1 or match2:
        print(f"FOUND: {n_orig} / {s_orig}")
    else:
        print(f"NOT FOUND: {n_orig} / {s_orig}")
