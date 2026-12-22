"""The maths of this Reel: Rs 3,000 at the end of every month, an ASSUMED 12% a year (1% a month),
compounded monthly. Isha adds from 25 to 35 and then leaves it alone; Kabir adds from 35 to 60.
Run: python calc.py"""
M, R = 3000, 0.12 / 12


def inr(n):
    s = str(int(round(n)))
    h, t = s[:-3], s[-3:]
    p = []
    while len(h) > 2:
        p.insert(0, h[-2:])
        h = h[:-2]
    return "₹" + ",".join(([h] if h else []) + p + [t])


def path(start, stop, end=60):
    """{age: value} at each birthday, and the total put in."""
    v, out, put = 0.0, {}, 0
    for age in range(start, end):
        for _ in range(12):
            v *= 1 + R
            if age < stop:
                v += M
                put += M
        out[age + 1] = round(v)
    return out, put


isha, isha_in = path(25, 35)
kabir, kabir_in = path(35, 60)

if __name__ == "__main__":
    print("Isha puts in", inr(isha_in), "| Kabir puts in", inr(kabir_in))
    print("Isha ", ", ".join(f"{a}: {inr(v)}" for a, v in isha.items()))
    print("Kabir", ", ".join(f"{a}: {inr(v)}" for a, v in kabir.items()))
    for m in (10_00_000, 1_00_00_000):
        print("Isha passes", inr(m), "at", next(a for a, v in isha.items() if v >= m))
    print("coins at Rs 4 lakh each: Isha", isha[60] / 4e5, "Kabir", kabir[60] / 4e5)
