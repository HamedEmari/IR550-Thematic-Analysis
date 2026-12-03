"""Run: python extract.py  (requires: pip install openpyxl)
Reads Papers/<Company>/*.txt and quantum_50_sources.xlsx; writes data/passages.csv.
"""
from pathlib import Path
from openpyxl import load_workbook
from datetime import date, datetime
import csv
import re

ROOT = Path(__file__).resolve().parent
PAPERS = ROOT / 'Papers'
EXCEL = ROOT / 'quantum_50_sources.xlsx'
OUT = ROOT / 'data' / 'passages.csv'

wb = load_workbook(EXCEL, read_only=True, data_only=True)
ws = wb['50 Sources']
metadata = {}
for company, rank, title, publication_date, url in ws.iter_rows(min_row=2, max_col=5, values_only=True):
    if not company or rank is None:
        continue
    key = (str(company).strip(), int(rank))
    if key in metadata:
        raise ValueError(f'Duplicate Excel source: {key}')
    metadata[key] = (title or '', publication_date, url or '')

rows = []
seen = set()
for path in sorted(PAPERS.rglob('*.txt')):
    company = path.parent.name
    # Splits at the filename prefix ending in '-<rank>-'; works with Dwave-10-...
    match = re.match(r'^.+?-(\d+)-', path.name)
    if not match:
        raise ValueError(f'Filename must contain -rank-: {path}')
    rank = int(match.group(1))
    key = (company, rank)
    if key not in metadata:
        raise ValueError(f'No Excel metadata for {path}: {key}')
    if key in seen:
        raise ValueError(f'Duplicate local company/rank: {key}')
    seen.add(key)
    title, publication_date, url = metadata[key]
    if isinstance(publication_date, (datetime, date)):
        publication_date = publication_date.strftime('%Y-%m-%d')
    doc_id = re.sub(r'[^A-Z0-9]', '', company.upper()) + f'-{rank:03d}'
    text = path.read_text(encoding='utf-8-sig').replace('\r\n', '\n').replace('\r', '\n')
    blocks = [b.strip() for b in re.split(r'\n\s*\n+', text) if b.strip()]
    for n, block in enumerate(blocks, 1):
        rows.append({
            'passage_id': f'{doc_id}-P{n:03d}', 'document_id': doc_id,
            'company': company, 'rank': rank, 'title': title,
            'publication_date': publication_date or '', 'source_url': url,
            'file_path': str(path.relative_to(ROOT)), 'passage_number': n,
            'text': block,
        })

unmatched = set(metadata) - seen
if unmatched:
    raise ValueError(f'Excel has no matching TXT file for: {sorted(unmatched)}')
if not rows:
    raise ValueError('No text blocks found')
OUT.parent.mkdir(exist_ok=True, parents=True)
with OUT.open('w', newline='', encoding='utf-8-sig') as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)
print(f'Extracted {len(rows)} passages from {len(seen)} sources to {OUT}')
