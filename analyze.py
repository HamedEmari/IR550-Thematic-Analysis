"""
IR550 simple rule-based quantitative charts.
Inputs: data/passages.csv and codebook.py
Outputs: four PNG charts, four CSV count tables, and evidence_matches.csv in results/.

"""
from pathlib import Path
from collections import Counter
import csv
import re

import matplotlib.pyplot as plt
import numpy as np

from codebook import THEMES, COUNTRIES, INSTITUTIONS, ORGANIZATIONS

ROOT = Path(__file__).resolve().parent
INPUT = ROOT / "data" / "passages.csv"
RESULTS = ROOT / "results"
GROUPS = {
    "themes": THEMES,
    "countries": COUNTRIES,
    "institutions": INSTITUTIONS,
    "organizations": ORGANIZATIONS,
}


def term_pattern(term):
    """Match complete words/phrases; avoid matching e.g. US inside 'business'."""
    escaped = re.escape(term).replace(r"\ ", r"\s+")
    flags = 0 if term in {"US", "UK", "EU", "UN", "ISO", "BIS"} else re.IGNORECASE
    return re.compile(r"(?<!\w)" + escaped + r"(?!\w)", flags)


def write_csv(path, fields, records):
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)


def plot_themes(counts, totals, companies):
    labels = list(THEMES)
    x = np.arange(len(companies))
    width = 0.8 / len(labels)
    fig, ax = plt.subplots(figsize=(11, 6))
    all_rates = []

    for i, label in enumerate(labels):
        rates = [
            100 * counts[("themes", label, c)] / totals[c]
            for c in companies
        ]

        all_rates.extend(rates)

        bars = ax.bar(
            x - 0.4 + width * (i + 0.5),
            rates,
            width,
            label=label
        )

        # Show percentages above the bars
        ax.bar_label(
            bars,
            labels=[f"{rate:.1f}%" if rate > 0 else "" for rate in rates],
            padding=3,
            rotation=90,
            fontsize=8
        )

    ax.set_xticks(x, companies)
    ax.set_ylabel("Passages mentioning theme (%)")
    ax.set_title("Thematic references by publishing company (rule-based)")
    ax.legend(fontsize=9)
    ax.set_ylim(
    0,
    max(all_rates, default=0) * 1.25 if any(all_rates) else 1
    )
    fig.tight_layout()
    fig.savefig(RESULTS / "themes_by_company.png", dpi=180)
    plt.close(fig)


def plot_entities(group, labels_dict, counts, companies, limit=15):
    labels = sorted(labels_dict, key=lambda label: (-sum(counts[(group, label, c)] for c in companies), label))
    labels = [label for label in labels if sum(counts[(group, label, c)] for c in companies) > 0][:limit]
    if not labels:
        print(f"No {group} matches; skipping chart")
        return
    values = np.array([[counts[(group, label, c)] for c in companies] for label in labels], dtype=float)
    masked = np.ma.masked_equal(values, 0)
    colormap = plt.colormaps["viridis"].copy()
    colormap.set_bad("white")
    fig, ax = plt.subplots(figsize=(10, max(5, 0.42 * len(labels) + 1)))
    im = ax.imshow(masked, cmap=colormap, vmin=1, aspect="auto")
    ax.set_xticks(np.arange(len(companies)), companies, rotation=30, ha="right")
    ax.set_yticks(np.arange(len(labels)), labels)
    ax.set_title(f"{group.title()} mentioned by company (rule-based)")
    for r in range(len(labels)):
        for col in range(len(companies)):
            count = int(values[r, col])
            if count:
                # Get color of the heatmap cell
                red, green, blue, _ = im.cmap(im.norm(count))

                # Calculate brightness
                luminance = (
                    0.2126 * red
                    + 0.7152 * green
                    + 0.0722 * blue
                )

                # Dark background = white text
                # Light background = black text
                text_color = "black" if luminance > 0.5 else "white"

                ax.text(
                    col, r, str(count),
                    ha="center",
                    va="center",
                    fontsize=9,
                    fontweight="bold",
                    color=text_color
                )
    fig.colorbar(im, ax=ax, label="Passages mentioning entity")
    fig.tight_layout()
    fig.savefig(RESULTS / f"{group}_by_company.png", dpi=180)
    plt.close(fig)


def main():
    if not INPUT.exists():
        raise SystemExit("Missing data/passages.csv; run python extract.py first")
    with INPUT.open(newline="", encoding="utf-8-sig") as handle:
        passages = list(csv.DictReader(handle))
    if not passages:
        raise SystemExit("No passages found")
    RESULTS.mkdir(exist_ok=True, parents=True)
    companies = sorted({row["company"] for row in passages})
    totals = Counter(row["company"] for row in passages)
    counts = Counter()
    evidence = []
    compiled = {
        group: {label: [term_pattern(term) for term in terms] for label, terms in dictionary.items()}
        for group, dictionary in GROUPS.items()
    }
    for row in passages:
        company = row["company"]
        passage = row["text"]
        for group, dictionary in compiled.items():
            for label, patterns in dictionary.items():
                found = []
                for pattern in patterns:
                    found.extend(m.group(0) for m in pattern.finditer(passage))
                if found:
                    counts[(group, label, company)] += 1  # once per passage, not per occurrence
                    evidence.append({
                        "group": group,
                        "label": label,
                        "company": company,
                        "passage_id": row["passage_id"],
                        "document_id": row["document_id"],
                        "file_path": row["file_path"],
                        "matched_terms": "; ".join(sorted(set(found), key=str.lower)),
                        "text": passage,
                    })

    write_csv(RESULTS / "evidence_matches.csv",
              ["group", "label", "company", "passage_id", "document_id", "file_path", "matched_terms", "text"], evidence)
    for group, dictionary in GROUPS.items():
        records = [{
            "label": label,
            "company": company,
            "passage_count": counts[(group, label, company)],
            "total_company_passages": totals[company],
            "percent_of_company_passages": round(100 * counts[(group, label, company)] / totals[company], 2),
        } for label in dictionary for company in companies]
        write_csv(RESULTS / f"{group}_by_company.csv",
                  ["label", "company", "passage_count", "total_company_passages", "percent_of_company_passages"], records)

    plot_themes(counts, totals, companies)
    for group in ("countries", "institutions", "organizations"):
        plot_entities(group, GROUPS[group], counts, companies)
    print(f"Analyzed {len(passages)} passages from {len(companies)} companies.")
    print(f"Saved PNG charts and CSV tables in: {RESULTS}")
    print(f"Saved {len(evidence)} evidence links in results/evidence_matches.csv")


if __name__ == "__main__":
    main()
