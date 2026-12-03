"""Run website: streamlit run analyze.py
Requires pip install streamlit pandas plotly; run python extract.py first.
Click a bar or use the selector to inspect matching passage and original TXT.
"""
from pathlib import Path
import csv
import html
import re
from collections import Counter

import pandas as pd
import plotly.express as px
import streamlit as st
from codebook import THEMES, COUNTRIES, INSTITUTIONS, ORGANIZATIONS

ROOT = Path(__file__).resolve().parent
CSV = ROOT / 'data' / 'passages.csv'
st.set_page_config(page_title='IR550 Evidence Explorer', layout='wide')
st.title('IR550 — Evidence Explorer')
st.caption('Rule-based mentions only • each term counts once per passage • no AI')

if not CSV.exists():
    st.error('First run: python extract.py')
    st.stop()

@st.cache_data

def load():
    with CSV.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

ROWS = load()

# Match complete words/phrases, not substrings inside other words.
def patterns(aliases):
    return [re.compile(r'(?<!\w)' + re.escape(a).replace(r'\ ', r'\s+') + r'(?!\w)',
                       0 if a in {'US', 'UK', 'EU', 'UN', 'ISO', 'BIS'} else re.I)
            for a in aliases if a]

def spans(text, aliases):
    result = set()
    for p in patterns(aliases):
        result.update((m.start(), m.end()) for m in p.finditer(text))
    return sorted(result)

GROUPS = {'Themes': THEMES, 'Countries': COUNTRIES,
          'Institutions': INSTITUTIONS, 'Organizations': ORGANIZATIONS}

# One evidence record per (category, named item, passage).
evidence = []
for row in ROWS:
    for group, dictionary in GROUPS.items():
        for label, aliases in dictionary.items():
            if spans(row['text'], aliases):
                evidence.append({'group': group, 'label': label,
                                 'company': row['company'], 'passage_id': row['passage_id']})

st.metric('Documents', len({r['document_id'] for r in ROWS}))
st.metric('Passages', len(ROWS))
kind = st.radio('Explore', list(GROUPS), horizontal=True)
companies = sorted({r['company'] for r in ROWS})
selected_companies = st.multiselect('Publishing companies', companies, default=companies)
filtered = [e for e in evidence if e['group'] == kind and e['company'] in selected_companies]
count = Counter((e['label'], e['company']) for e in filtered)
labels = sorted({e['label'] for e in filtered}, key=lambda x: -sum(count[(x,c)] for c in companies))
if not labels:
    st.info('No matching terms for these filters.')
    st.stop()

chart_rows = [{'item': label, 'company': company, 'passages': count[(label,company)]}
              for label in labels for company in selected_companies if count[(label,company)] > 0]
chart_data = pd.DataFrame(chart_rows)
fig = px.bar(chart_data, x='passages', y='item', color='company',
             orientation='h', barmode='group', height=max(400, 27*len(labels) + 120))
fig.update_layout(yaxis={'categoryorder':'array', 'categoryarray':list(reversed(labels))},
                  xaxis_title='Passages mentioning item', yaxis_title=None)
st.caption('Select a bar to inspect evidence. The selectors below also work independently.')
event = st.plotly_chart(fig, on_select='rerun', selection_mode='points', use_container_width=True, key='evidence_chart')
points = event.selection.points if event and event.selection else []
clicked = None
if points:
    p = points[0]
    if isinstance(p.get('customdata'), (tuple,list)) and p['customdata']:
        clicked = p['customdata'][0]
    elif 'y' in p:
        clicked = p['y']
item = st.selectbox('Item', labels, index=labels.index(clicked) if clicked in labels else 0)
company = st.selectbox('Company', ['All companies'] + selected_companies)
matching_ids = {e['passage_id'] for e in filtered if e['label']==item
                and (company=='All companies' or e['company']==company)}
matches = [r for r in ROWS if r['passage_id'] in matching_ids]
st.write(f'**{len(matches)} matching passages**')
if not matches:
    st.stop()

options = {f"{r['passage_id']} | {r['company']} | {r['title'][:75]}": r for r in matches}
selection = st.selectbox('Open source passage', list(options))
row = options[selection]
aliases = GROUPS[kind][item]

def mark(text, matches):
    # Avoid HTML injection from TXT source and safely highlight matching terms.
    pieces, last = [], 0
    for a,b in matches:
        if a < last:
            continue
        pieces.append(html.escape(text[last:a]))
        pieces.append('<mark style="background:#ffd36d;color:#111">'+html.escape(text[a:b])+'</mark>')
        last = b
    pieces.append(html.escape(text[last:]))
    return ''.join(pieces)

st.markdown(f"**Passage:** `{row['passage_id']}` · **Document:** `{row['document_id']}`")
st.write(row['title'])
st.caption(f"Publication date: {row['publication_date'] or 'Unknown'}")
if row['source_url']:
    st.markdown(f"[Original publication]({row['source_url']})")
st.markdown('#### Exact extracted passage')
st.markdown('<div style="padding:14px;border:1px solid #aaa;border-radius:8px;white-space:pre-wrap">'
            + mark(row['text'], spans(row['text'], aliases)) + '</div>', unsafe_allow_html=True)

st.markdown('#### Original TXT document')
source = (ROOT / row['file_path']).resolve()
try:
    source.relative_to(ROOT.resolve())
    if not source.is_file() or source.suffix.lower() != '.txt':
        raise ValueError('TXT source not found')
    original = source.read_text(encoding='utf-8-sig').replace('\r\n','\n').replace('\r','\n')
    # Find selected passage within the source, preserving full text.
    match = re.search(re.escape(row['text']), original)
    if match:
        start, end = match.span()
        document_html = (html.escape(original[:start]) +
                         '<span style="background:#fff0c4;border-left:4px solid #c18b12">' +
                         mark(original[start:end], spans(original[start:end], aliases)) +
                         '</span>' + html.escape(original[end:]))
        st.caption('Selected passage shaded; exact matching terms highlighted in yellow.')
    else:
        document_html = mark(original, spans(original, aliases))
        st.warning('Passage could not be located verbatim; highlighting terms in full document instead.')
    st.markdown('<div style="max-height:520px;overflow:auto;white-space:pre-wrap;'
                'font-family:Georgia,serif;line-height:1.65;padding:16px;border:1px solid #aaa">'
                + document_html + '</div>', unsafe_allow_html=True)
except (OSError, ValueError) as ex:
    st.warning(f'Original TXT unavailable: {ex}')

# Download the evidence associated with the selected entity.
download_columns = ['passage_id','document_id','company','title','publication_date','source_url','file_path','text']
st.download_button('Download matching passages CSV',
                   pd.DataFrame(matches)[download_columns].to_csv(index=False).encode('utf-8-sig'),
                   file_name='ir550_evidence.csv', mime='text/csv')
