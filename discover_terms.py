import pandas as pd
import json
from collections import Counter

df = pd.read_csv("data/ai_reviews.csv")

categories = [
    "ip_terms",
    "institutions",
    "countries",
    "partners",
    "governance_security_terms",
    "discovered_terms",
]

for category in categories:
    counter = Counter()

    for value in df[category].dropna():
        terms = json.loads(value)

        # Count each term once per passage
        counter.update(set(terms))

    print(f"\n{'=' * 60}")
    print(category.upper())
    print("=" * 60)

    for term, count in counter.most_common(30):
        print(f"{count:4}  {term}")
