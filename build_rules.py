"""Generate a reviewable entity dictionary from Gemini's candidate terms."""
from pathlib import Path
from collections import defaultdict
import csv
import json
import re
from codebook import (COUNTRY_ALIASES, INSTITUTION_ALIASES,
                      PARTNER_ALIASES, EXCLUDED_PARTNER_TERMS)

DATA = Path('data')
CANDIDATES = DATA / 'codebook_candidates.csv'
OUTPUT = DATA / 'entity_dictionary.json'
REVIEW = DATA / 'entity_aliases_for_review.csv'


def tokens(value):
    return re.sub(r'[^\w]+', '', value.casefold())


def split_variants(raw):
    return [x.strip() for x in (raw or '').split(';') if x.strip()]


def main():
    if not CANDIDATES.exists():
        raise FileNotFoundError(CANDIDATES)

    with CANDIDATES.open(encoding='utf-8-sig', newline='') as file:
        candidates = list(csv.DictReader(file))

    fixed = {
        'countries': COUNTRY_ALIASES,
        'institutions': INSTITUTION_ALIASES,
        'partners': PARTNER_ALIASES,
    }
    output = {category: defaultdict(set) for category in fixed}
    rows = []

    for category, entities in fixed.items():
        for canonical, aliases in entities.items():
            output[category][canonical].update([canonical, *aliases])

    for record in candidates:
        category = record['category']
        if category not in fixed:
            continue

        original = record['canonical_term'].strip()
        variants = [original, *split_variants(record.get('raw_variants', ''))]
        selected = original
        status = 'AUTO_CANDIDATE'

        for canonical, aliases in fixed[category].items():
            if any(tokens(v) == tokens(a) for v in variants for a in [canonical, *aliases]):
                selected = canonical
                status = 'CURATED_ALIAS'
                break

        # Do not interpret generic partner descriptors as named organizations.
        if category == 'partners' and (
            original.casefold() in EXCLUDED_PARTNER_TERMS
            or original.casefold().startswith(('academic partners ', 'universities '))
            or len(original.strip()) <= 2
        ):
            status = 'EXCLUDED_GENERIC_OR_AMBIGUOUS'
        else:
            # Keep candidate labels, including low-frequency items, but flag them.
            output[category][selected].update(variants)

        rows.append({
            'category': category, 'gemini_canonical': original,
            'canonical': selected, 'status': status,
            'ai_passage_count': record.get('passage_count', ''),
            'aliases': '; '.join(variants),
        })

    clean = {
        category: {
            name: sorted(aliases, key=str.casefold)
            for name, aliases in sorted(items.items())
        }
        for category, items in output.items()
    }
    OUTPUT.write_text(json.dumps(clean, indent=2, ensure_ascii=False), encoding='utf-8')
    with REVIEW.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print('Entity dictionary:', OUTPUT)
    print('Review list:', REVIEW)
    for category, items in clean.items():
        print(f'{category}: {len(items)} canonical labels (including unverified candidates)')


if __name__ == '__main__':
    main()
