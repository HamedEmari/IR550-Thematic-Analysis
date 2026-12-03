from pathlib import Path
import csv
import re

REGISTRY = Path("data/source_registry.csv")
OUTPUT = Path("data/passages.csv")

passages = []
document_count = 0

with REGISTRY.open("r", encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)

    for document in reader:
        path = Path(document["file_path"])

        if not path.is_file():
            raise FileNotFoundError(f"Missing document: {path}")

        # Read the complete document.
        text = path.read_text(encoding="utf-8-sig")

        # Normalize line-ending styles without changing wording.
        text = text.replace("\r\n", "\n").replace("\r", "\n")

        # Split at blank lines, including multiple blank lines.
        blocks = re.split(r"\n[ \t]*\n+", text)

        # Remove empty blocks and surrounding whitespace.
        blocks = [block.strip() for block in blocks if block.strip()]

        document_count += 1

        for number, block in enumerate(blocks, start=1):
            passage_id = f"{document['document_id']}-P{number:03d}"

            passages.append({
                "passage_id": passage_id,
                "document_id": document["document_id"],
                "company": document["company"],
                "rank": document["rank"],
                "title": document["title"],
                "publication_date": document["publication_date"],
                "source_url": document["source_url"],
                "file_path": document["file_path"],
                "passage_number": number,
                "word_count": len(block.split()),
                "text": block,
            })

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

fieldnames = [
    "passage_id",
    "document_id",
    "company",
    "rank",
    "title",
    "publication_date",
    "source_url",
    "file_path",
    "passage_number",
    "word_count",
    "text",
]

with OUTPUT.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(passages)

print(f"Documents processed: {document_count}")
print(f"Passages extracted: {len(passages)}")
print(f"Exported to: {OUTPUT}")

print("\nPassages per company:")
for company in sorted(set(p["company"] for p in passages)):
    count = sum(p["company"] == company for p in passages)
    print(f"  {company}: {count}")