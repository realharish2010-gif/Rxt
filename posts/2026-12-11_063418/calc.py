"""The Reel's money maths, computed in code (never typed by hand). Run: python3 -I calc.py"""
import json


def inr(n):
    s = str(int(round(n)))
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return "₹" + ",".join(parts + [tail])


MONTHLY, YEARS, RATE, CAP = 10000, 25, 0.12, 36
yearly = MONTHLY * 12
v, vals = 0.0, []
for y in range(1, YEARS + 1):
    v = v * (1 + RATE) + yearly      # one yearly saving, then a year of growth at the assumed rate
    vals.append(round(v))
out = {"yearly": yearly, "put_in": yearly * YEARS, "final": vals[-1], "vals": vals,
       "coins": [max(1, round(CAP * x / vals[-1])) for x in vals]}
if __name__ == "__main__":
    print(inr(yearly), inr(out["put_in"]), inr(out["final"]))
    for y, (x, c) in enumerate(zip(vals, out["coins"]), 1):
        print(y, x, inr(x), c)
    print("put-in coins", max(1, round(CAP * out["put_in"] / vals[-1])))
    print(json.dumps(out["vals"]))
