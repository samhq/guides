"""Three ways a "safe" table leaks, on a small made-up example, and the fixes.

    python3 snippets/suppression_demo.py

1. A total row undoes primary suppression when only one cell is hidden.
2. Two published tables that differ by a filter can be subtracted.
3. Exact percentages next to rounded counts give the true counts back.
"""
from fractions import Fraction

THRESHOLD = 5

# Children aged 12-23 months and those vaccinated, by district, in one month.
districts = {"North": (38, 45), "South": (51, 60), "East": (3, 4), "West": (29, 35)}
total_num = sum(n for n, d in districts.values())
total_den = sum(d for n, d in districts.values())


def primary(num, den):
    return num < THRESHOLD or den - num < THRESHOLD


def show(title, hidden):
    print(title)
    for name, (num, den) in districts.items():
        cell = "suppressed" if name in hidden else f"{num}/{den}"
        print(f"  {name:<6} {cell:>12}")
    print(f"  {'Total':<6} {f'{total_num}/{total_den}':>12}")


print("1. A total row and one hidden cell\n")
hidden = {name for name, (n, d) in districts.items() if primary(n, d)}
show("Primary suppression only:", hidden)
known_num = sum(n for name, (n, d) in districts.items() if name not in hidden)
known_den = sum(d for name, (n, d) in districts.items() if name not in hidden)
print(f"  -> East = total - the rest = {total_num - known_num}/{total_den - known_den}: suppression undone\n")

# Secondary suppression: also hide the visible cell with the smallest denominator.
second = min((d, name) for name, (n, d) in districts.items() if name not in hidden)[1]
show(f"With secondary suppression (also hiding {second}):", hidden | {second})
print(f"  -> East + {second} = {total_num - known_num + districts[second][0]}/"
      f"{total_den - known_den + districts[second][1]} together; neither can be told apart\n")

print("2. Two tables that differ by a filter\n")
all_children = {"North": (38, 45)}
girls = {"North": (35, 40)}
n_all, d_all = all_children["North"]
n_girls, d_girls = girls["North"]
print(f"  North, all children: {n_all}/{d_all}   (safe: 38 and 7 are both >= {THRESHOLD})")
print(f"  North, girls:        {n_girls}/{d_girls}   (safe: 35 and 5 are both >= {THRESHOLD})")
print(f"  -> North, boys = {n_all - n_girls}/{d_all - d_girls}: 3 of 5 boys vaccinated, 2 not\n")

print("3. Rounded counts with an exact percentage\n")
num, den, percent = 4, 6, 66.7          # true counts, and the percentage computed from them
r_num, r_den = 5 * round(num / 5), 5 * round(den / 5)
print(f"  published: {r_num} vaccinated of {r_den} children (rounded to 5), {percent}%")
# Which denominators round to r_den, and which fractions give the published percentage?
candidates = [(n, d) for d in range(max(1, r_den - 2), r_den + 3) for n in range(d + 1)
              if 5 * round(n / 5) == r_num and round(100 * n / d, 1) == percent]
print(f"  -> counts consistent with both: {', '.join(f'{n}/{d}' for n, d in candidates)}")
print(f"     (the percentage alone narrows it to fractions equal to {Fraction(num, den)})")
