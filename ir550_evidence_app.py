"""IR550 Evidence Explorer: local chart-to-source browser.

Run in your IR project root with:
    streamlit run ir550_evidence_app.py
Requires data/passages.csv, data/rule_coded_passages.csv,
data/rule_entity_mentions.csv; source_registry.csv and entity_dictionary.json recommended.
"""
from __future__ import annotations

import csv
import html
import json
import re
from pathlib import Path
from collections import Counter

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
THEMES = ["IPR", "International Institutions", "COOP", "GOV & SEC"]
CATEGORIES = {"Countries": "countries", "Institutions": "institutions", "Organizations": "partners"}
PUBLISHER_SELF = {
    "Amazon": {"amazon", "amazon web services", "aws"},
    "D-Wave": {"d-wave", "d-wave quantum inc.", "d-wave inc."},
    "Google": {"google", "google quantum ai", "alphabet"},
    "IBM": {"ibm", "ibm quantum", "international business machines"},
    "IonQ": {"ionq", "ionq inc."},
}

st.set_page_config(page_title="IR550 | Evidence Explorer", page_icon="🔎", layout="wide")
st.html("""<style>
.block-container{max-width:1550px;padding-top:1.5rem;}
[data-testid="stMetricValue"]{font-weight:750}
.ir-note{color:#64748b;font-size:.88rem}
.ir-document{font-family:Georgia,serif;line-height:1.8;font-size:15px;max-height:650px;overflow:auto;border:1px solid #cbd5e1;border-radius:12px;padding:18px;background:#fcfcfb;color:#172033}
.ir-block{margin:0 0 15px;padding:7px 10px;border-left:3px solid transparent;white-space:pre-wrap;overflow-wrap:anywhere}
.ir-selected{background:#fff7dd;border-left-color:#e1a52b}
.ir-line{background:#ffe2a3;border-radius:2px}
.ir-match{background:#ffc857;border-bottom:2px solid #b45309;border-radius:2px;font-weight:700}
.ir-num{font-family:monospace;color:#64748b;font-size:.75rem;margin-right:8px}
.ir-evidence{background:#f5f8fc;color:#172033;padding:15px;border-radius:10px;border:1px solid #d8e2ef;line-height:1.75;font-size:15px;white-space:pre-wrap;overflow-wrap:anywhere}
</style>""")


def read_csv_file(name, required=True):
    path = DATA / name
    if not path.exists():
        if required:
            st.error(f"Missing required file: {path}")
            st.stop()
        return pd.DataFrame()
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")


def as_list(value):
    if isinstance(value, list):
        return value
    if not value or not isinstance(value, str):
        return []
    try:
        parsed = json.loads(value)
        return parsed if isinstance(parsed, list) else []
    except (ValueError, TypeError):
        return []


def load_all():
    passages = read_csv_file("passages.csv")
    coded = read_csv_file("rule_coded_passages.csv")
    mentions = read_csv_file("rule_entity_mentions.csv")
    registry = read_csv_file("source_registry.csv", required=False)
    ai = read_csv_file("ai_reviews.csv", required=False)
    dic_path = DATA / "entity_dictionary.json"
    aliases = json.loads(dic_path.read_text(encoding="utf-8")) if dic_path.exists() else {}
    needed_p = {"passage_id", "document_id", "company", "text"}
    needed_c = {"passage_id", "rule_themes"}
    needed_m = {"passage_id", "category", "canonical_entity"}
    for df, need, name in [(passages,needed_p,"passages.csv"),(coded,needed_c,"rule_coded_passages.csv"),(mentions,needed_m,"rule_entity_mentions.csv")]:
        missing = need-set(df.columns)
        if missing:
            st.error(f"{name} is missing expected columns: {', '.join(sorted(missing))}")
            st.stop()
    if passages.passage_id.duplicated().any():
        st.error("Duplicate passage IDs in passages.csv. Correct the extraction before browsing.")
        st.stop()
    passages = passages.drop_duplicates("passage_id").copy()
    # Avoid merging columns that have the same name but different meanings.
    metadata = coded[[c for c in ["passage_id","rule_themes","rule_subthemes"] if c in coded.columns]].drop_duplicates("passage_id")
    passages = passages.merge(metadata, on="passage_id", how="left", validate="one_to_one")
    passages["rule_themes"] = passages["rule_themes"].fillna("[]")
    if not registry.empty and "document_id" in registry:
        fields = [c for c in ["document_id","file_path","title","source_url","publication_date"] if c in registry.columns]
        source_meta = registry[fields].drop_duplicates("document_id")
        for col in fields:
            if col != "document_id" and col in passages.columns:
                source_meta = source_meta.rename(columns={col: f"registry_{col}"})
        passages = passages.merge(source_meta, on="document_id", how="left", validate="many_to_one")
    if not ai.empty and "passage_id" in ai.columns:
        ai = ai.drop_duplicates("passage_id", keep="last").copy()
    return passages, mentions, ai, aliases


P, M, AI, ALIASES = load_all()
COMPANIES = sorted(P.company.unique().tolist())
PASSAGE_INDEX = P.set_index("passage_id", drop=False)


def entry_value(row, name, default=""):
    value = row.get(name, default)
    return str(value) if pd.notna(value) else default


def source_field(row, name):
    return entry_value(row, f"registry_{name}", entry_value(row, name))


def safe_document_path(raw):
    if not raw:
        return None
    path = Path(raw)
    if not path.is_absolute():
        path = ROOT / path
    path = path.resolve()
    # Only read source files within the project root.
    try:
        path.relative_to(ROOT.resolve())
    except ValueError:
        return None
    return path if path.is_file() and path.suffix.lower() == ".txt" else None


def regex_list(mode, selection, entity, row):
    terms = []
    if mode == "themes":
        try:
            from codebook import THEMES as CB_THEMES
            for pats in CB_THEMES.get(selection, {}).values():
                for pat in pats:
                    try:
                        terms.append(re.compile(pat, re.IGNORECASE))
                    except re.error:
                        pass
        except ImportError:
            pass
        if selection == "International Institutions":
            pid=entry_value(row,"passage_id")
            names=M[(M.category=="institutions") & (M.passage_id==pid)].canonical_entity.unique().tolist()
            for name in names:
                terms += alias_patterns("institutions", name)
    elif entity:
        terms = alias_patterns(selection, entity)
    return terms


def alias_patterns(category, entity):
    name_list = ALIASES.get(category, {}).get(entity, [])
    aliases = list(dict.fromkeys([entity, *name_list]))
    output = []
    for term in aliases:
        if not term or len(term.strip()) < 2:
            continue
        literal = re.escape(term).replace(r"\ ", r"\s+")
        flags = 0 if term in {"US", "UK", "EU", "UN", "IP", "ISO", "BIS", "IEC", "JT", "NRC"} else re.IGNORECASE
        output.append(re.compile(r"(?<!\w)" + literal + r"(?!\w)", flags))
    return output


def hit_spans(text, patterns):
    spans = []
    for pat in patterns:
        spans += [(m.start(), m.end()) for m in pat.finditer(text)]
    spans = sorted(set(spans))
    distinct = []
    for start, end in spans:
        if distinct and start < distinct[-1][1]:
            if end > distinct[-1][1]:
                distinct[-1] = (distinct[-1][0], end)
        else:
            distinct.append((start, end))
    return distinct


def sentences_with_hits(text, spans):
    if not spans:
        return []
    boundaries = [0]
    # Avoid splitting decimal numbers and many abbreviations by requiring a following capital.
    for m in re.finditer(r"(?<=[.!?])\s+(?=[\"“'(A-Z])", text):
        boundaries.append(m.end())
    boundaries.append(len(text))
    hits = []
    for a, b in zip(boundaries, boundaries[1:]):
        if any(s < b and e > a for s, e in spans):
            hits.append((a,b))
    return hits


def colored_html(text, patterns, selected=False):
    spans = hit_spans(text,patterns)
    sentences = sentences_with_hits(text, spans)
    coords = {0,len(text)}
    for a,b in spans+sentences:
        coords.update((a,b))
    parts=[]
    sorted_coords = sorted(coords)
    for a,b in zip(sorted_coords,sorted_coords[1:]):
        if a==b:continue
        fragment = html.escape(text[a:b])
        if any(a>=x and b<=y for x,y in spans):
            parts.append(f'<mark class="ir-match">{fragment}</mark>')
        elif any(a>=x and b<=y for x,y in sentences):
            parts.append(f'<span class="ir-line">{fragment}</span>')
        else:
            parts.append(fragment)
    return ''.join(parts)


def format_passage(passage, patterns):
    return f'<div class="ir-evidence">{colored_html(passage, patterns, True)}</div>'


def full_source(row, patterns):
    raw = source_field(row, "file_path")
    path = safe_document_path(raw)
    if path is None:
        st.warning("The TXT source could not be found inside this project. Passage evidence is still available above; check source_registry.csv file_path.")
        return
    text = path.read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
    blocks = [b.strip() for b in re.split(r"\n[ \t]*\n+", text) if b.strip()]
    selected_text = entry_value(row,"text").strip()
    num = entry_value(row,"passage_number")
    if not num:
        m = re.search(r"-P(\d+)$",entry_value(row,"passage_id"))
        num = m.group(1) if m else ""
    selected_idx = int(num)-1 if str(num).isdigit() else -1
    # Explicitly verify that chosen block corresponds to stored passage.
    if not (0 <= selected_idx < len(blocks) and blocks[selected_idx] == selected_text):
        selected_idx = next((i for i,b in enumerate(blocks) if b == selected_text), -1)
    if selected_idx < 0:
        st.warning("Exact paragraph alignment could not be verified; showing original text with no claimed selected block.")
    markup = []
    for i, block in enumerate(blocks):
        active = i == selected_idx
        cls = "ir-block ir-selected" if active else "ir-block"
        markup.append(f'<div id="src-{i+1}" class="{cls}"><span class="ir-num">§{i+1}</span>{colored_html(block, patterns if active else [],active)}</div>')
    st.html('<div class="ir-document">'+''.join(markup)+'</div>')
    st.caption(f"Full original TXT: {path.relative_to(ROOT)} · highlighted block §{selected_idx+1 if selected_idx>=0 else 'unverified'}")


def evidence_for(mode, label, company, analysis="Rule-based"):
    if analysis == "Gemini-derived" and not AI.empty:
        ai_col = "themes" if mode == "themes" else {"countries":"countries","institutions":"institutions","partners":"partners"}[mode]
        ids = AI[AI[ai_col].map(lambda v: label in as_list(v))].passage_id
        return P[P.passage_id.isin(ids) & P.company.isin(COMPANIES if company=="All companies" else [company])].copy()
    selected_companies = set(COMPANIES if company == "All companies" else [company])
    if mode == "themes":
        rows = P[P.company.isin(selected_companies) & P.rule_themes.map(lambda v: label in as_list(v))].copy()
        return rows
    matched = M[(M.category == mode) & (M.canonical_entity == label)]
    return P[P.passage_id.isin(matched.passage_id) & P.company.isin(selected_companies)].copy()


def evidence_counts(mode, companies, analysis="Rule-based"):
    if analysis == "Gemini-derived" and not AI.empty:
        col = "themes" if mode == "themes" else mode
        frame=AI.merge(P[["passage_id","company"]],on="passage_id",how="inner")
        rec=[]
        for _,p in frame[frame.company.isin(companies)].iterrows():
            for label in set(as_list(p[col])):
                if label and (mode != "themes" or label in THEMES):
                    rec.append((p.company,label,p.passage_id))
        return pd.DataFrame(rec,columns=["company","label","passage_id"])
    if mode == "themes":
        rec=[]
        for _,p in P[P.company.isin(companies)].iterrows():
            for theme in as_list(p.rule_themes):
                if theme in THEMES:rec.append((p.company,theme,p.passage_id))
        return pd.DataFrame(rec,columns=["company","label","passage_id"])
    joined = M[M.category==mode][["passage_id","canonical_entity"]].drop_duplicates()
    joined=joined.merge(P[["passage_id","company"]],on="passage_id",how="inner")
    joined=joined[joined.company.isin(companies)]
    return joined.rename(columns={"canonical_entity":"label"})


def chart_counts(records, companies, mode, top_n, pct):
    if records.empty:
        return pd.DataFrame(columns=["company","label","count","value"])
    agg=records.groupby(["label","company"],as_index=False).passage_id.nunique().rename(columns={"passage_id":"count"})
    totals=agg.groupby("label")["count"].sum().sort_values(ascending=False)
    if mode != "themes":
        agg=agg[agg.label.isin(totals.head(top_n).index)]
    denominators=P.groupby("company").passage_id.nunique().to_dict()
    agg["value"] = agg.apply(lambda r: round(100*r["count"]/denominators[r["company"]],2) if pct else r["count"],axis=1)
    return agg


st.title("IR550 · Evidence Explorer")
st.caption("Chart → matching passage IDs → source metadata → exact text → highlighted original TXT")

with st.sidebar:
    st.header("Explore")
    dimension=st.radio("Chart",["Major themes", "Countries", "Institutions", "Organizations"],index=1)
    analysis=st.selectbox("Coding source", ["Rule-based", "Gemini-derived"] if not AI.empty else ["Rule-based"])
    company=st.selectbox("Publishing company",["All companies",*COMPANIES])
    top_n=st.slider("Top entities displayed",5,35,20,5) if dimension!="Major themes" else 4
    pct=st.toggle("Show share of company passages (%)", value=(dimension=="Major themes"))
    exclude_self=st.checkbox("Exclude publisher self-references",value=True) if dimension=="Organizations" else False
    search=st.text_input("Find a theme or entity",placeholder="e.g., NIST, Japan, licensing")
    st.divider()
    st.caption("Organizations are name mentions or AI-proposed partners, not independently verified partnerships.")

mode="themes" if dimension=="Major themes" else CATEGORIES[dimension]
active_companies=COMPANIES if company=="All companies" else [company]
records=evidence_counts(mode,active_companies,analysis)
if exclude_self and mode=="partners" and not records.empty:
    records=records[~records.apply(lambda r: str(r.label).lower().strip() in PUBLISHER_SELF.get(r.company,set()),axis=1)]
if search.strip() and not records.empty:
    records=records[records.label.str.contains(re.escape(search.strip()),case=False,regex=True)]
chart=chart_counts(records,active_companies,mode,top_n,pct)

m1,m2,m3=st.columns(3)
m1.metric("Source documents",P.document_id.nunique())
m2.metric("Extracted passages",P.passage_id.nunique())
m3.metric("Evidence matches in view",records.passage_id.nunique() if not records.empty else 0)

st.subheader(f"{analysis} · {dimension} by publishing company")
st.caption("Click a bar to choose its company and entity, or use the selectors below. Each bar counts distinct passages, not repeated words.")

selected_label=None
selected_company=company
if not chart.empty:
    order=chart.groupby("label")["count"].sum().sort_values(ascending=True).index.tolist()
    fig=px.bar(chart,x="value",y="label",color="company",orientation="h",barmode="group",custom_data=["label","company","count"],category_orders={"label":order},labels={"value":"Passages (%)" if pct else "Matching passages","label":"", "company":"Publisher"},height=max(390,34*len(order)+140))
    fig.update_traces(hovertemplate="%{customdata[1]} · %{customdata[0]}<br>Passages: %{customdata[2]}<br>Value: %{x}<extra></extra>")
    fig.update_layout(margin=dict(l=10,r=20,t=20,b=10),legend=dict(orientation="h",y=1.08),clickmode="event+select")
    event=st.plotly_chart(fig,key=f"chart_{analysis}_{mode}_{company}_{top_n}_{pct}_{search}_{exclude_self}",on_select="rerun",selection_mode="points",width="stretch")
    pts=event.selection.points if event and event.selection else []
    if pts:
        custom=pts[0].get("customdata",[])
        if len(custom)>=2:
            selected_label,selected_company=str(custom[0]),str(custom[1])
else:
    st.info("No matching records for this filter.")

possible=sorted(chart.label.unique()) if not chart.empty else []
if possible:
    if selected_label not in possible:
        selected_label=possible[0]
    st.divider()
    st.subheader("Evidence drill-down")
    left,right=st.columns([2,1])
    with left:
        label=st.selectbox("Theme or entity",possible,index=possible.index(selected_label),key=f"pick_{analysis}_{mode}_{selected_label}_{company}")
    with right:
        focus_options=["All companies",*active_companies]
        selected_default=selected_company if selected_company in focus_options else "All companies"
        focus=st.selectbox("Show evidence from",focus_options,index=focus_options.index(selected_default),key=f"focus_{analysis}_{mode}_{selected_label}_{selected_default}_{company}")
    selected_label=label
    evidence=evidence_for(mode,selected_label,focus,analysis)
    if exclude_self and mode=="partners":
        evidence=evidence[~evidence.company.map(lambda c:selected_label.lower().strip() in PUBLISHER_SELF.get(c,set()))]
    evidence=evidence.sort_values(["company","document_id","passage_id"])
    st.write(f"**{len(evidence)} passages** in **{evidence.document_id.nunique()} documents** for **{selected_label}**.")
    if not evidence.empty:
        st.caption("Select a passage below to open its exact source text.")
        options=evidence.passage_id.tolist()
        def display_pid(pid):
            rr=PASSAGE_INDEX.loc[pid]
            snippet=re.sub(r"\s+"," ",entry_value(rr,"text"))[:85]
            return f"{pid} · {entry_value(rr,'company')} · {snippet}{'…' if len(snippet)==85 else ''}"
        evidence_table=evidence[[c for c in ["passage_id","document_id","company","publication_date","text"] if c in evidence.columns]].copy()
        evidence_table["text"] = evidence_table["text"].str.replace(r"\s+", " ", regex=True).str.slice(0, 160)
        table_event=st.dataframe(evidence_table, hide_index=True, width="stretch", height=min(320, 85+35*len(evidence_table)), selection_mode="single-row", on_select="rerun", key=f"table_{analysis}_{mode}_{selected_label}_{focus}")
        chosen_indices = table_event.selection.rows
        default_pid=options[chosen_indices[0]] if chosen_indices else options[0]
        pid=st.selectbox("Open passage", options, index=options.index(default_pid), format_func=display_pid, key=f"passage_{analysis}_{mode}_{selected_label}_{focus}_{default_pid}")
        row=PASSAGE_INDEX.loc[pid]
        st.markdown(f"**Source document:** `{entry_value(row,'document_id')}` · **Publisher:** {entry_value(row,'company')} · **Date:** {source_field(row,'publication_date') or 'Not recorded'}")
        title=source_field(row,"title")
        if title:st.write(f"**Title:** {title}")
        url=source_field(row,"source_url")
        if url.startswith("https://") or url.startswith("http://"):
            st.link_button("Open original publication webpage",url)
        patterns=regex_list(mode,selected_label, None if mode=="themes" else selected_label, row)
        matched=hit_spans(entry_value(row,"text"),patterns)
        st.markdown("#### Matched passage")
        st.html(format_passage(entry_value(row,"text"),patterns))
        if not matched:
            st.caption("No exact keyword span could be reconstructed for this match; the complete passage is highlighted as the evidence unit.")
        else:
            terms=sorted(set(entry_value(row,"text")[a:b] for a,b in matched),key=str.casefold)
            st.caption("Matched text: "+", ".join(terms[:20]))
        st.markdown("#### Original TXT document")
        st.caption("Selected paragraph is shaded. Matching phrases are gold and their containing sentences are lightly highlighted. All other original paragraphs remain available for context.")
        full_source(row,patterns)
        cols=[c for c in ["passage_id","document_id","company","publication_date","file_path","text"] if c in evidence.columns]
        with st.expander("View or download all matching CSV evidence"):
            st.dataframe(evidence[cols],hide_index=True,width="stretch")
            st.download_button("Download matching passages CSV",evidence[cols].to_csv(index=False).encode("utf-8-sig"),file_name=f"IR550_{mode}_{re.sub('[^a-zA-Z0-9]+','_',selected_label)}.csv",mime="text/csv")
    else:
        st.info("No evidence for that selection.")

st.divider()
st.caption("Data provenance: data/passages.csv + data/rule_coded_passages.csv + data/rule_entity_mentions.csv + data/source_registry.csv + Papers/*.txt. Rule matches indicate textual mentions, not endorsement or a verified partnership. This app does not send source material to an AI API.")
