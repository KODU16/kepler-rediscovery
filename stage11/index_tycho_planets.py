"""Index Tycho Opera Omnia pages that may contain planetary observations."""

from pathlib import Path
import csv
import re
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
VOLUME_DIR = ROOT.parent
OUT = ROOT / "data" / "historical_knowledge" / "tycho_planet_page_index.csv"
OFFSETS = {"x": 42, "xi": 14, "xii": 14, "xiii": 18}
BODY_TERMS = {
    "Mercury": ("MERCUR",),
    "Venus": ("VENER", "VENUS"),
    "Mars": ("MARTIS", "MARS"),
    "Jupiter": ("IOVIS", "JOVIS", "JUPITER"),
    "Saturn": ("SATURN",),
}


def main():
    rows = []
    for volume, offset in OFFSETS.items():
        document = pymupdf.open(VOLUME_DIR / f"第{volume}卷.pdf")
        for index, page in enumerate(document):
            if index < 14:
                continue
            text = page.get_text()
            upper = text.upper()
            matches = [body for body, terms in BODY_TERMS.items()
                       if any(term in upper for term in terms)]
            if not matches:
                continue
            year_hits = re.findall(r"\b(15\d{2}|1600|1601)\b", text)
            has_observation_markers = any(term in upper for term in
                ("DIE", "OBSERU", "OBSERV", "DIST", "ALTIT", "DECLIN", "LONGIT"))
            rows.append(dict(volume=volume, pdf_page=index + 1,
                             print_page=index + 1 - offset, bodies="|".join(matches),
                             year_candidates="|".join(dict.fromkeys(year_hits)),
                             page_role="observation_or_reduction_candidate" if has_observation_markers
                             else "planet_mention_candidate",
                             excerpt=" ".join(text.split())[:800]))
    with OUT.open("w", newline="", encoding="utf-8-sig") as destination:
        writer = csv.DictWriter(destination, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print("candidate pages", len(rows), "output", OUT)


if __name__ == "__main__":
    main()
