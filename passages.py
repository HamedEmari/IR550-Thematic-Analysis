from pathlib import Path
from openpyxl import load_workbook
from collections import Counter

# count documents

papers = Path("Papers")
files = list(papers.rglob("*.txt"))

print("Total txt files: ", len(files))
print("\nFiles per company: ")

for folder in sorted(papers.iterdir()):
    if folder.is_dir():
        count = len(list(folder.rglob("*.txt")))
        print(f" {folder.name}: {count}")

# Inspect Excel metadata
wb = load_workbook("quantum_50_sources.xlsx", read_only=True, data_only=True)

print("\nExcel worksheets:", wb.sheetnames)

ws = next(
    (sheet for sheet in wb.worksheets
     if sheet.cell(1, 1).value == "Company"),
    None
)

if ws is None:
    raise ValueError("Could not find the source table.")

records = [
    row for row in ws.iter_rows(min_row=2, max_col=5, values_only=True)
    if row[0] is not None
]

print("Excel source records:", len(records))

print("\nExcel companies:")
for company, count in sorted(Counter(row[0] for row in records).items()):
    print(f"  {company}: {count}")