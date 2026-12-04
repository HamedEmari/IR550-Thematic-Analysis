"""IR550: Create reviewable candidate codebook and initial charts from Gemini passage reviews.

Run from the repository root: python build_codebook.py
Required: data/ai_reviews.csv; optional data/passages.csv for evidence previews.
Install matplotlib for PNG charts: python -m pip install matplotlib
"""
from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

REVIEWS = Path('data/ai_reviews.csv')
PASSAGES = Path('data/passages.csv')
DATA = Path('data')
RESULTS = Path('results')

CATEGORIES = [
    'ip_terms', 'institutions', 'countries', 'companies_mentioned',
    'partners', 'governance_security_terms', 'discovered_terms'
]
THEMES = ['IPR', 'International Institutions', 'COOP', 'GOV & SEC']

# Curated exact aliases. Unlisted names remain visible as distinct candidates.
ALIASES = {
    'countries': {
        'United States': ['U.S.', 'US', 'USA', 'United States', 'America', 'U.S.A.'],
        'United Kingdom': ['UK', 'U.K.', 'United Kingdom'],
        'South Korea': ['South Korea', 'Republic of Korea'],
    },
    'institutions': {
        'NIST': ['NIST', 'National Institute of Standards and Technology',
                 'National Institute Standards & Technology',
                 'U.S. National Institute of Standards and Technology',
                 'US National Institute of Standards and Technology'],
        'IETF': ['IETF', 'Internet Engineering Task Force (IETF)', 'Internet Engineering Task Force'],
        'NCCoE': ['NCCoE', 'National Cybersecurity Center of Excellence (NCCoE)',
                  'National Cybersecurity Center of Excellence'],
        'WEF': ['WEF', 'World Economic Forum'],
        'UN SDGs': ['SDGs', 'United Nations Sustainable Development Goals'],
    },
    'ip_terms': {
        'Patents': ['patent', 'patents', 'Patents', 'patenting'],
        'Patent portfolios': ['patent portfolio', 'patent portfolios'],
        'Open source': ['open-source', 'open source', 'open-sourcing'],
        'Trade secrets': ['trade secrets', 'trade-secrets', 'trade secret'],
    },
    'partners': {
        'D-Wave': ['D-Wave', 'D-Wave Quantum Inc.'],
        'Davidson Technologies': ['Davidson', 'Davidson Technologies'],
        'AWS': ['AWS', 'Amazon Web Services'],
    },
    'companies_mentioned': {
        'D-Wave': ['D-Wave', 'D-Wave Quantum Inc.'],
        'AWS': ['AWS', 'Amazon Web Services'],
    },
    'governance_security_terms': {
        'Quantum-safe': ['quantum safe', 'quantum-safe'],
        'Government': ['government', 'governments'],
    },
    'discovered_terms': {
        'Open source': ['open source', 'open-source'],
        'Quantum-safe cryptography': ['quantum safe cryptography', 'quantum-safe cryptography'],
    },
}

# This is only an exact-name normalization for Gemini outputs; it does not
# independently scan original text and cannot recover missed entities.
def norm(s: str) -> str:
    return re.sub(r'\s+', ' ', s.strip()).casefold()

LOOKUPS = {}
for category, groups in ALIASES.items():
    d = {}
    for canonical, variants in groups.items():
        for value in [canonical, *variants]:
            k = norm(value)
            if k in d and d[k] != canonical:
                raise ValueError(f'Ambiguous alias in {category}: {value}')
            d[k] = canonical
    LOOKUPS[category] = d


def canonicalize(category: str, term: str) -> str:
    term = re.sub(r'\s+', ' ', str(term).strip())
    return LOOKUPS.get(category, {}).get(norm(term), term)


def parse_list(value, field, passage_id):
    if value is None or not str(value).strip():
        return []
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError as e:
        raise ValueError(f'Invalid JSON for {field} at {passage_id}: {e}') from e
    if not isinstance(parsed, list):
        raise ValueError(f'Expected a list for {field} at {passage_id}')
    return [str(v).strip() for v in parsed if str(v).strip()]


def write_csv(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    if not REVIEWS.exists():
        raise FileNotFoundError(f'Missing {REVIEWS}; run ai_review.py first')
    with REVIEWS.open(encoding='utf-8-sig', newline='') as f:
        reviews = list(csv.DictReader(f))
    if not reviews:
        raise ValueError('AI review file has no records')
    ids = [r['passage_id'] for r in reviews]
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate passage IDs in AI review CSV')

    original_text = {}
    if PASSAGES.exists():
        with PASSAGES.open(encoding='utf-8-sig', newline='') as f:
            original_text = {r['passage_id']: r.get('text', '') for r in csv.DictReader(f)}

    observations = defaultdict(lambda: {'ids': set(), 'companies': set(), 'variants': Counter()})
    rows_by_category = defaultdict(list)
    company_theme = Counter()
    company_counts = Counter()
    theme_totals = Counter()
    category_company_entity = Counter()
    reviews_containing_field = Counter()

    for r in reviews:
        pid, company = r['passage_id'], r['company']
        company_counts[company] += 1
        themes = set(parse_list(r.get('themes'), 'themes', pid))
        for theme in themes:
            if theme not in THEMES:
                print(f'WARNING unknown theme at {pid}: {theme}')
                continue
            company_theme[company, theme] += 1
            theme_totals[theme] += 1

        for cat in CATEGORIES:
            if cat not in r:
                continue
            raw_values = parse_list(r.get(cat), cat, pid)
            if raw_values:
                reviews_containing_field[cat] += 1
            per_passage = defaultdict(set)
            for raw in raw_values:
                label = canonicalize(cat, raw)
                per_passage[label].add(raw)
            for label, variants in per_passage.items():
                k = (cat, norm(label))
                obs = observations[k]
                obs['canonical'] = label
                obs['ids'].add(pid)
                obs['companies'].add(company)
                for raw in variants:
                    obs['variants'][raw] += 1
                category_company_entity[cat, label, company] += 1

    candidate_rows = []
    for (cat, _), obs in observations.items():
        ids_sorted = sorted(obs['ids'])
        example_id = ids_sorted[0]
        label = obs['canonical']
        is_self_reference = (
            cat in ('partners', 'companies_mentioned') and
            any(norm(c) == norm(label) or
                (norm(c) == 'amazon' and norm(label) == 'aws') or
                (norm(c) == 'd-wave' and norm(label) == 'd-wave')
                for c in obs['companies'])
        )
        candidate_rows.append({
            'category': cat,
            'canonical_term': label,
            'passage_count': len(obs['ids']),
            'company_count': len(obs['companies']),
            'companies': '; '.join(sorted(obs['companies'])),
            'raw_variants': '; '.join(sorted(obs['variants'])),
            'sample_passage_ids': '; '.join(ids_sorted[:5]),
            'sample_text': re.sub(r'\s+', ' ', original_text.get(example_id, ''))[:220],
            'review_status': 'REVIEW',
            'notes': 'Check self-reference / actual relationship' if is_self_reference else '',
        })

    candidate_rows.sort(key=lambda x: (x['category'], -x['passage_count'], x['canonical_term'].casefold()))
    write_csv(DATA / 'codebook_candidates.csv', list(candidate_rows[0].keys()), candidate_rows)

    companies = sorted(company_counts)
    theme_rows = [
        {'company': c, 'total_reviewed_passages': company_counts[c],
         **{t: company_theme[c, t] for t in THEMES},
         **{t + ' (%)': round(100 * company_theme[c, t] / company_counts[c], 1) for t in THEMES}}
        for c in companies
    ]
    write_csv(DATA / 'themes_by_company.csv', list(theme_rows[0].keys()), theme_rows)

    for cat, stem in [('countries', 'countries_by_company'),
                      ('institutions', 'institutions_by_company'),
                      ('partners', 'partners_by_company')]:
        labels = sorted({label for category, label, _ in category_company_entity if category == cat},
                        key=lambda label: (-sum(category_company_entity[cat, label, c] for c in companies), label.casefold()))
        matrix = [
            {'entity': label, 'total_passages': sum(category_company_entity[cat, label, c] for c in companies),
             **{c: category_company_entity[cat, label, c] for c in companies}}
            for label in labels
        ]
        write_csv(DATA / f'{stem}.csv', ['entity', 'total_passages', *companies], matrix)
        rows_by_category[cat] = matrix

    # Charts are optional; all CSVs are created even without matplotlib.
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print('Install matplotlib for PNG charts: python -m pip install matplotlib')
    else:
        RESULTS.mkdir(parents=True, exist_ok=True)
        fig, ax = plt.subplots(figsize=(10, 5))
        x = list(range(len(companies)))
        width = 0.18
        for j, theme in enumerate(THEMES):
            values = [
                100 * company_theme[c, theme] / company_counts[c]
                for c in companies
            ]

            bars = ax.bar(
                [i + (j - 1.5) * width for i in x],
                values,
                width=width,
                label=theme
            )

            # Display percentages above bars
            ax.bar_label(
                bars,
                fmt='%.1f%%',
                padding=3,
                fontsize=7,
                rotation=90
            )

        ax.set_ylim(
            0,
            max(
                100 * company_theme[c, theme] / company_counts[c]
                for c in companies
                for theme in THEMES
            ) * 1.25
        )
        ax.set_xticks(x, companies)
        ax.set_ylabel('Percentage of reviewed passages')
        ax.set_title('AI-coded major themes by publishing company')
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(RESULTS / 'themes_by_company.png', dpi=180)
        plt.close(fig)

    for cat, stem in [
        ('countries', 'countries_by_company'),
        ('institutions', 'institutions_by_company')
    ]:
        top = rows_by_category[cat][:20]

        if not top:
            continue

        import numpy as np

        values = np.array([
            [int(row[c]) for c in companies]
            for row in top
        ])

        fig, ax = plt.subplots(
            figsize=(10, max(5, 0.38 * len(top) + 1.5))
        )

        # Mask zero values
        masked = np.ma.masked_equal(values, 0)

        # Make zero values transparent
        cmap = plt.colormaps["viridis"].copy()
        cmap.set_bad((1, 1, 1, 0))

        # Create heatmap
        im = ax.imshow(
            masked,
            aspect='auto',
            cmap=cmap,
            vmin=1
        )

        # Add numbers to nonzero cells
        for i in range(values.shape[0]):
            for j in range(values.shape[1]):
                value = values[i, j]

                if value > 0:
                    ax.text(
                        j, i, str(value),
                        ha='center',
                        va='center',
                        color='white' if im.norm(value) < 0.6 else 'black',
                        fontsize=9,
                        fontweight='bold'
                    )

        ax.set_xticks(range(len(companies)), companies)
        ax.set_yticks(
            range(len(top)),
            [row['entity'] for row in top]
        )

        ax.set_title(
            f'AI-extracted {cat.replace("_", " ")} by company (top 20)'
        )

        fig.colorbar(
            im,
            ax=ax,
            label='Passages with extracted entity'
        )

        fig.tight_layout()

        fig.savefig(
            RESULTS / f'{stem}.png',
            dpi=180
        )

        plt.close(fig)

    print(f'Reviewed passages: {len(reviews)}')
    print(f'Candidate codebook entries: {len(candidate_rows)}')
    print(f'Company/theme table: {DATA / "themes_by_company.csv"}')
    print(f'Candidate terms: {DATA / "codebook_candidates.csv"}')
    print('Named-entity tables: countries_by_company.csv, institutions_by_company.csv, partners_by_company.csv')
    print('Charts (if matplotlib installed): results/*.png')
    if 'companies_mentioned' not in reviews[0]:
        print('NOTE: companies_mentioned absent; only partner organizations are available.')
    print('NOTE: Counts are AI-extracted passage counts, not verified raw text keyword frequencies.')

if __name__ == '__main__':
    main()
