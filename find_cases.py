import re

cases = []
with open("pdf_text.txt", "r", encoding="utf-8") as f:
    text = f.read()

# We can manually define some more cases from the PDF or regex for them.
# The PDF sections are:
# "Zero High Card Points held by opponents"
# "1 High Card Point held by opponents - The Jack"
# "2 High Card Points held by opponents - The Queen"
# etc.

# Let's extract a few from the Q section
q_cases = [
    ("AKJ10x", "x", 4, "37", "A K J 10 x"),
    ("AKJx", "x", 3, "24", "A K J x"),
    ("AKJ9x", "xx", 5, "43"), # let's not guess, I will just grep the file for A K J
    ("AQxx", "Jxxx", 4, "24"),
]
