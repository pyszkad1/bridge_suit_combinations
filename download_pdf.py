import urllib.request
import re

url = "https://www.bridge.dk/2131/Klub1/SuitCombinations.pdf"
urllib.request.urlretrieve(url, "SuitCombinations.pdf")
print("Downloaded pdf.")
