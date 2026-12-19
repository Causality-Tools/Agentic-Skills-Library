"""Builds the two pricing workbooks of the invented bid: the buyer's blank form and the commercial lead's filled copy.

    python3 -I tests/fixtures-bids-more/make_fixture.py

Everything is synthetic. The planted faults are listed in truth.json. Re-running gives the same cells; the
file bytes may differ (zip times), so received.csv is rewritten with the new fingerprint.
"""
import datetime, hashlib, pathlib
import openpyxl

HERE = pathlib.Path(__file__).resolve().parent
BID = HERE / "pricing" / "bids" / "example-downs-2027"
WHEN = datetime.datetime(2026, 12, 1, 9, 0, 0)
HEADER = ["Ref", "Item", "Unit", "Quantity", "Rate", "Line total"]
ROWS = [  # ref, item, unit, buyer's quantity
    ("P1", "Licence and hosting", "year", 1),
    ("P2", "Configuration and implementation", "day", None),
    ("P3", "Training sessions (half a day each)", "session", 4),
    ("P4", "Service manager", "day", None),
    ("P5", "Solution design", "day", None),
    ("P6", "Other items (describe)", "", None),
    ("P7", "Exit and handover support", "day", None),
]
FILLED = {  # the commercial lead's entries: quantity, rate (their price), line total as typed
    "P1": (1, 18000, 18000),
    "P2": (30, 950, 27500),        # planted: 30 x 950 is 28,500
    "P3": (4, 600, 2400),
    "P4": (24, 900, 21600),        # planted: the answer Q3 says one day every week
    "P5": (5, 1100, 5500),
    "P6": (8, 950, 7600),          # planted: described as data migration, which is out of scope
}


def build(filled):
    wb = openpyxl.Workbook()
    wb.properties.creator, wb.properties.created, wb.properties.modified = "invented", WHEN, WHEN
    ins = wb.active
    ins.title = "Instructions"
    for i, line in enumerate([
        "Example Downs Library Service - pricing schedule - tender EDLS-2027-011 (invented, synthetic)",
        "Complete the Price sheet. All prices exclude tax and are fixed for the term (specification 5.1, 5.2).",
        "Travel and expenses are included in the rates (specification 5.3).",
        "Do not add, remove or reorder rows (specification 5.4). Every row of the Price sheet must be completed.",
    ], start=1):
        ins.cell(i, 1, line)
    ws = wb.create_sheet("Price")
    ws.cell(1, 1, "Pricing schedule - EDLS-2027-011")
    for c, h in enumerate(HEADER, start=1):
        ws.cell(3, c, h)
    for r, (ref, item, unit, qty) in enumerate(ROWS, start=4):
        ws.cell(r, 1, ref); ws.cell(r, 2, item); ws.cell(r, 3, unit)
        if qty is not None:
            ws.cell(r, 4, qty)
        if filled and ref in filled:
            q, rate, total = filled[ref]
            ws.cell(r, 4, q); ws.cell(r, 5, rate); ws.cell(r, 6, total)
            if ref == "P6":
                ws.cell(r, 2, "Other items (describe): Data migration")
    ws.row_dimensions[10].hidden = True   # planted: P7, exit and handover, is required and hidden
    ws.cell(11, 2, "Total (excluding tax)")
    if filled:
        ws.cell(11, 6, sum(v[2] for v in filled.values()))
    return wb


def main():
    build(False).save(BID / "received" / "pricing-schedule.xlsx")
    build(FILLED).save(BID / "answers" / "files" / "pricing-schedule.xlsx")
    lines = ["file,bytes,sha256,recorded_on"] + [f"{p.name},{p.stat().st_size},{hashlib.sha256(p.read_bytes()).hexdigest()},2026-12-01"
                                                  for p in sorted((BID / "received").iterdir()) if p.is_file()]
    (BID / "received.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("built 2 workbooks")


if __name__ == "__main__":
    main()
