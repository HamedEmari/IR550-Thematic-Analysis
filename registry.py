from pathlib import Path
from openpyxl import load_workbook
import re
import csv
import datetime

PAPERS = Path("Papers")
EXCEL = Path("quantum_50_sources.xlsx")

# Read metadata from Excel
wb = load_workbook(EXCEL, read_only=True, data_only=True)
ws = wb["50 Sources"]

metadata = {}

for company, rank, title, date, url in ws.iter_rows(
    min_row=2, max_col=5, values_only=True
):
    if company is None:
        continue

    key = (str(company).strip(), int(rank))

    if key in metadata:
        raise ValueError(f"Duplicate Excel record: {key}")

    metadata[key] = {
        "title": title,
        "date": date,
        "url": url,
    }

# Match TXT files
matched = 0
unmatched = []

for path in sorted(PAPERS.rglob("*.txt")):

    company = path.parent.name

    # Extract rank from filename
    match = re.match(r"^[^-]+-(\d+)-", path.name)

    if not match:
        unmatched.append((str(path), "Invalid filename"))
        continue

    rank = int(match.group(1))
    key = (company, rank)

    if key not in metadata:
        unmatched.append((str(path), "Missing Excel metadata"))
        continue

    matched += 1
    print(f"MATCH: {company} | Rank {rank}")

print(f"\nMatched: {matched}")
print(f"Unmatched: {len(unmatched)}")

for path, reason in unmatched:
    print(f"UNMATCHED: {path} — {reason}")


# Create output directory
output_dir = Path("data")
output_dir.mkdir(parents=True, exist_ok=True)

registry = []
seen_ids = set()

for path in sorted(PAPERS.rglob("*.txt")):
    company = path.parent.name
    match = re.match(r"^[^-]+-(\d+)-", path.name)

    if not match:
        continue

    rank = int(match.group(1))
    key = (company, rank)

    if key not in metadata:
        continue

    # Create a stable document identifier
    company_code = re.sub(r"[^A-Z0-9]", "", company.upper())
    document_id = f"{company_code}-{rank:03d}"

    if document_id in seen_ids:
        raise ValueError(f"Duplicate document ID: {document_id}")

    seen_ids.add(document_id)

    record = metadata[key]
    publication_date = record["date"]

    if isinstance(publication_date, (datetime.datetime, datetime.date)):
        publication_date = publication_date.strftime("%Y-%m-%d")


    registry.append({
        "document_id": document_id,
        "company": company,
        "rank": rank,
        "title": record["title"] or "",
        "publication_date": publication_date or "",
        "source_url": record["url"] or "",
        "file_path": path.as_posix(),
    })

# Confirm that all Excel records were matched
if len(registry) != len(metadata):
    raise ValueError(
        f"Registry contains {len(registry)} documents, "
        f"but Excel contains {len(metadata)} records."
    )

# Export CSV
output_file = output_dir / "source_registry.csv"

with output_file.open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=registry[0].keys())
    writer.writeheader()
    writer.writerows(registry)

print(f"\nExported {len(registry)} records to {output_file}")