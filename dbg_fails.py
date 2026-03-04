import main
import sys

# The ones that probably failed from the run output:
cases = [
    ("AKQT9", "x", 5, "AKQT9/x 5 tricks"),
    ("AKQTx", "x", 4, "AKQTx/x 4 tricks"),
    ("AKJT9", "xx", 5, "AKJT9/xx 5 tricks"),
    ("AQJT", "xxx", 4, "AQJT/xxx 4 tricks"),
    ("AQJ9", "xxxx", 4, "AQJ9/xxxx 4 tricks"),
    ("AJTx", "Qxx", 4, "AJTx/Qxx 4 tricks"),
    ("QJTx", "Axx", 4, "QJTx/Axx 4 tricks"),
]

print("Computing exact percentages for failed cases...")
for n, s, t, desc in cases:
    main._dd_cache.clear()
    r = main.analyze(n, s, verbose=False)
    pct = r[t]["opt_best"]
    print(f"{desc}: {pct:.1f}%")
