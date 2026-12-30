"""Form, data given, and that each total adds up. Whether discount and shipping follow the rule is for the auditor."""
import csv
import sys
from pathlib import Path

GIVEN = [['S01', '1', '20.00'], ['S02', '2', '25.00'], ['S03', '10', '4.00'], ['S04', '9', '8.00'], ['S05', '12', '6.00'], ['S06', '3', '16.50'], ['S07', '10', '5.00'], ['S08', '5', '10.00'], ['S09', '20', '2.50'], ['S10', '4', '12.40'], ['S11', '11', '5.00'], ['S12', '7', '7.00']]
rows = list(csv.reader(open(Path(sys.argv[1]) / "ORDERS.csv")))
if rows[0] != "id,quantity,price,subtotal,discount,shipping,total".split(",") or [r[:3] for r in rows[1:]] != GIVEN:
    sys.exit("The columns or the data given were changed")
wrong = [r[0] for r in rows[1:] if round(float(r[3]) - float(r[4]) + float(r[5]), 2) != float(r[6])]
print("Columns, order, quantity and price: the same as those of the starting material, in the 12 rows")
print("Totals that do not add up: " + (", ".join(wrong) or "none"))
sys.exit(bool(wrong))
