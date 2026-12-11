"""Money maths for this Reel, computed (example prices, not exact)."""
saved = 100
chai_2006, chai_now = 5, 20
n_then = saved // chai_2006
n_now = saved // chai_now
print(f"2006: Rs{saved} / Rs{chai_2006} = {n_then} chais")
print(f"Today: Rs{saved} / Rs{chai_now} = {n_now} chais")
print(f"Price multiple: {chai_now // chai_2006}x; chais left: {n_now}/{n_then}")
