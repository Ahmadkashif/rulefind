"""Write the made-up shop table used by the demo, with seven mistakes put in on purpose."""
import csv
import random
from pathlib import Path

r = random.Random(11)
STORES = [("S01", "Marlow", "South"), ("S02", "Kerrin", "South"), ("S03", "Tolby", "North"), ("S04", "Ashwick", "North"), ("S05", "Denholt", "East"), ("S06", "Pellam", "East"), ("S07", "Corrow", "West")]
GOODS = [("K-110", "Kettle", "Kitchen", 29), ("K-125", "Toaster", "Kitchen", 35), ("K-140", "Bread knife", "Kitchen", 12), ("G-210", "Hose", "Garden", 24), ("G-220", "Spade", "Garden", 31),
         ("G-233", "Seed tray", "Garden", 6), ("L-305", "Desk lamp", "Lighting", 42), ("L-318", "Bulb pack", "Lighting", 9), ("B-402", "Bath mat", "Bathroom", 18), ("B-417", "Towel", "Bathroom", 14)]
NOTES = ["Happy birthday", "Thank you", "Get well soon", "Good luck", "With love", "Congratulations"]
head = "sale_id,sold_on,store_id,store_city,region,product_code,product_name,category,price,quantity,currency,gift_note".split(",")
rows = []
for i in range(600):
    s, g = r.choice(STORES), r.choice(GOODS)
    rows.append([1001 + i, f"2026-{r.randrange(1, 7):02}-{r.randrange(1, 29):02}", *s, *g, r.choice((1, 1, 1, 2, 3)), "EUR", ""])
for i, n in zip(r.sample(range(600), 9), NOTES + NOTES[:3]):
    rows[i][11] = n
C = {n: i for i, n in enumerate(head)}
for i, col, new in [(41, "store_city", "Marlo"), (127, "category", "Lighting"), (203, "region", "West"), (288, "price", 53), (350, "product_name", "Hoes"), (431, "store_id", "S06"), (512, "product_code", "L-318")]:
    assert str(rows[i][C[col]]) != str(new), (i, col)
    rows[i][C[col]] = new
with open(Path(__file__).parent.parent / "src/rulefind/data/sales.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(head)
    w.writerows(rows)
