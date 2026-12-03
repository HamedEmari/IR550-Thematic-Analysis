"""Apply IR550 rule-based categories to full original passages, compare to AI.

Usage:
 python build_rules.py
 python apply_codebook.py
"""
from pathlib import Path
from collections import Counter, defaultdict
import csv
import json
import re
from codebook import THEMES, CODEBOOK_VERSION

DATA = Path('data')
PASSAGES = DATA / 'passages.csv'
AI_REVIEWS = DATA / 'ai_reviews.csv'
ENTITIES = DATA / 'entity_dictionary.json'
RESULTS = Path('results')
RESULTS.mkdir(exist_ok=True)

# Special short ambiguous acronyms need exact uppercase to avoid false hits.
CASE_SENSITIVE_ACRONYMS = {'US', 'UK', 'EU', 'UN', 'IP', 'ISO', 'BIS', 'IEC', 'JT', 'NRC'}
CATEGORY_COLUMNS = ['countries', 'institutions', 'partners']
THEME_NAMES = list(THEMES)


def compiled_phrase(term):
    # Literal whole phrase, allowing whitespace variation but NOT partial words.
    escaped = re.escape(term).replace(r'\ ', r'\s+')
    flags = 0 if term in CASE_SENSITIVE_ACRONYMS else re.IGNORECASE
    return re.compile(r'(?<!\w)' + escaped + r'(?!\w)', flags)


def compile_entities(entities):
    compiled = {}
    for category in CATEGORY_COLUMNS:
        compiled[category] = []
        for canonical, aliases in entities.get(category, {}).items():
            patterns = [compiled_phrase(a) for a in set(aliases) if a.strip()]
            compiled[category].append((canonical, patterns))
    return compiled


def load_ai():
    if not AI_REVIEWS.exists():
        return {}
    with AI_REVIEWS.open(encoding='utf-8-sig', newline='') as f:
        return {r['passage_id']: set(json.loads(r['themes'] or '[]'))
                for r in csv.DictReader(f)}


def write_rows(path, records, fields):
    with path.open('w', encoding='utf-8-sig', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)


def main():
    if not ENTITIES.exists():
        raise FileNotFoundError('First run: python build_rules.py')
    with PASSAGES.open(encoding='utf-8-sig', newline='') as f:
        passages = list(csv.DictReader(f))
    entities = json.loads(ENTITIES.read_text(encoding='utf-8'))
    entity_patterns = compile_entities(entities)
    theme_patterns = {
        theme: [(sub, [re.compile(p, re.IGNORECASE) for p in terms])
                for sub, terms in subsections.items()]
        for theme, subsections in THEMES.items()
    }
    ai = load_ai()
    wide = []
    entity_rows = []
    disagreements = []
    by_company_theme = defaultdict(Counter)
    by_company_entities = {k: defaultdict(Counter) for k in CATEGORY_COLUMNS}

    for p in passages:
        pid, company, text = p['passage_id'], p['company'], p['text']
        matched = {}
        for theme, subsections in theme_patterns.items():
            found = [sub for sub, patterns in subsections
                     if any(pattern.search(text) for pattern in patterns)]
            matched[theme] = found

        entity_hits = {}
        for category, patterns in entity_patterns.items():
            names = sorted(canonical for canonical, aliases in patterns
                           if any(pattern.search(text) for pattern in aliases))
            entity_hits[category] = names

        # Institutions explicitly named count as institutional-theme evidence.
        # Partners and countries do NOT automatically prove cooperation.
        if entity_hits['institutions'] and not matched['International Institutions']:
            matched['International Institutions'] = ['Named institution']

        themes = {name for name, hits in matched.items() if hits}
        for theme in themes:
            by_company_theme[company][theme] += 1
        for category, names in entity_hits.items():
            for name in names:
                by_company_entities[category][company][name] += 1
                entity_rows.append({
                    'passage_id': pid, 'document_id': p['document_id'],
                    'company': company, 'category': category,
                    'canonical_entity': name,
                    'interpretation': 'mention_only',
                })

        row = {
            'passage_id': pid, 'document_id': p['document_id'],
            'company': company, 'publication_date': p['publication_date'],
            'codebook_version': CODEBOOK_VERSION,
            'rule_themes': json.dumps(sorted(themes)),
            'rule_subthemes': json.dumps(matched),
            'countries': json.dumps(entity_hits['countries']),
            'institutions': json.dumps(entity_hits['institutions']),
            'organizations_mentioned': json.dumps(entity_hits['partners']),
        }
        for theme in THEME_NAMES:
            row['flag_' + theme.replace(' ', '_').replace('&', 'AND')] = int(theme in themes)
        wide.append(row)

        if pid in ai:
            for theme in THEME_NAMES:
                is_ai = theme in ai[pid]
                is_rule = theme in themes
                if is_ai != is_rule:
                    disagreements.append({
                        'passage_id': pid, 'company': company, 'theme': theme,
                        'gemini': int(is_ai), 'rule': int(is_rule),
                        'text_excerpt': text[:350].replace('\n', ' '),
                    })

    if not wide:
        raise ValueError('No passages found')
    write_rows(DATA / 'rule_coded_passages.csv', wide, list(wide[0]))
    write_rows(DATA / 'rule_entity_mentions.csv', entity_rows,
               ['passage_id','document_id','company','category','canonical_entity','interpretation'])
    write_rows(DATA / 'rule_ai_disagreements.csv', disagreements,
               ['passage_id','company','theme','gemini','rule','text_excerpt'])

    companies = sorted({p['company'] for p in passages})
    theme_rows = [{'company': c, 'passages': sum(p['company'] == c for p in passages),
                   **{theme: by_company_theme[c][theme] for theme in THEME_NAMES}}
                  for c in companies]
    write_rows(DATA / 'rule_themes_by_company.csv', theme_rows,
               ['company', 'passages', *THEME_NAMES])

    for category in CATEGORY_COLUMNS:
        names = sorted({n for counts in by_company_entities[category].values() for n in counts})
        rows = [{'entity': name, **{company: by_company_entities[category][company][name]
                                    for company in companies}} for name in names]
        write_rows(DATA / f'rule_{category}_by_company.csv', rows,
                   ['entity', *companies])

    print('Passages coded:', len(wide))
    print('Entity matches:', len(entity_rows))
    print('Gemini/rule disagreement rows:', len(disagreements))
    print('Outputs: data/rule_*.csv')
    print('Theme counts (may overlap):')
    for theme in THEME_NAMES:
        print(f'  {theme}: {sum(r[theme] for r in theme_rows)}')
    if len(ai) != len(wide):
        print('WARNING: AI comparison covers', len(ai), 'of', len(wide), 'passages')
    print('CAUTION: Candidate entities have not all been manually validated.')


if __name__ == '__main__':
    main()
