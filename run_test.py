import sys
import io
import main

with open("output.txt", "w", encoding="utf-8") as f:
    old = sys.stdout
    sys.stdout = f
    main.analyze('JTxx', 'A8xx', targets=[2, 3])
    sys.stdout = old
print("Done. See output.txt")
