"""
Smart Marks and GPA Planner
2026CSAE100 - Computational Thinking and Programming (ODD Sem 2026-27)

Course data format:
    {'Quiz':   {'weight': 10, 'max': 20,  'scored': 16},
     'Endsem': {'weight': 60, 'max': 100, 'scored': None}}   # None = pending
"""
import math

# (minimum percentage, letter, grade points) - editable for any university
DEFAULT_GRADE_SCALE = [
    (90, "O", 10),
    (80, "A+", 9),
    (70, "A", 8),
    (60, "B+", 7),
    (50, "B", 6),
    (45, "C", 5),
    (40, "P", 4),
    (0, "F", 0),
]


# ---------------------------------------------------------------- validation
def validate_components(course):
    """Raise ValueError if the course data is invalid."""
    if not course:
        raise ValueError("Course must have at least one component.")
    total_weight = 0.0
    for name, c in course.items():
        w, mx, sc = c.get("weight"), c.get("max"), c.get("scored")
        if w is None or w <= 0:
            raise ValueError(f"'{name}': weight must be positive.")
        if mx is None or mx <= 0:
            raise ValueError(f"'{name}': maximum marks must be positive.")
        if sc is not None and not (0 <= sc <= mx):
            raise ValueError(f"'{name}': marks scored must be between 0 and {mx}.")
        total_weight += w
    if not math.isclose(total_weight, 100.0, abs_tol=1e-9):
        raise ValueError(f"Weights must add up to 100 (got {total_weight}).")


def _check_percentage(p, label="Percentage"):
    if not (0 <= p <= 100):
        raise ValueError(f"{label} must be between 0 and 100.")


def _check_gp(gp):
    if not (0 <= gp <= 10):
        raise ValueError("Grade points must be between 0 and 10.")


# ------------------------------------------------------------ course marks
def weighted_progress(course):
    """Return (points_earned, completed_weight, pending_weight)."""
    earned = completed = pending = 0.0
    for c in course.values():
        if c["scored"] is None:
            pending += c["weight"]
        else:
            earned += c["weight"] * c["scored"] / c["max"]
            completed += c["weight"]
    return earned, completed, pending


def current_percentage(course):
    """Percentage over the completed components only."""
    earned, completed, _ = weighted_progress(course)
    if completed == 0:
        raise ValueError("No component has been graded yet.")
    return earned / completed * 100


def projected_percentage(course, expected):
    """
    Final percentage if pending components score `expected`
    ({component name: expected percentage 0-100}).
    """
    earned, _, _ = weighted_progress(course)
    for name, c in course.items():
        if c["scored"] is None:
            if name not in expected:
                raise ValueError(f"Expected score missing for '{name}'.")
            _check_percentage(expected[name], f"Expected % for '{name}'")
            earned += c["weight"] * expected[name] / 100
    return earned


def required_average_on_pending(course, target):
    """
    Return (status, required_average_percent).
    status: 'complete' | 'secured' | 'possible' | 'impossible'
    """
    _check_percentage(target, "Target")
    earned, _, pending = weighted_progress(course)
    if pending == 0:
        return "complete", None
    if earned >= target:
        return "secured", 0.0
    if earned + pending < target:
        return "impossible", (target - earned) / pending * 100
    return "possible", (target - earned) / pending * 100


def marks_needed_per_component(course, target):
    """Return (status, {pending component: marks needed out of its max})."""
    status, avg = required_average_on_pending(course, target)
    if status in ("complete", "impossible"):
        return status, {}
    needed = {n: round(c["max"] * avg / 100, 2)
              for n, c in course.items() if c["scored"] is None}
    return status, needed


def safety_buffer(course, target):
    """Overall points that can still be lost while keeping the target."""
    _check_percentage(target, "Target")
    earned, _, pending = weighted_progress(course)
    return earned + pending - target


def marks_you_can_lose(course, target):
    """
    Return (buffer_points, {pending component: max marks that can be lost
    if ALL the buffer were spent on that single component}).
    A negative buffer means the target is already unreachable.
    """
    buffer = safety_buffer(course, target)
    if buffer < 0:
        return buffer, {}
    lose = {}
    for n, c in course.items():
        if c["scored"] is None:
            lose[n] = round(min(c["max"], buffer / c["weight"] * c["max"]), 2)
    return buffer, lose


# ------------------------------------------------------------------ grades
def grade_from_percentage(p, scale=DEFAULT_GRADE_SCALE):
    """Return (letter, grade_points) for a percentage."""
    _check_percentage(p)
    for minimum, letter, gp in sorted(scale, reverse=True):
        if p >= minimum:
            return letter, gp
    raise ValueError("Grade scale has no entry for this percentage.")


def points_to_next_grade(p, scale=DEFAULT_GRADE_SCALE):
    """Return (next_letter, percentage_points_needed), or None if at top."""
    _check_percentage(p)
    higher = sorted(m for m, _, _ in scale if m > p)
    if not higher:
        return None
    next_min = higher[0]
    letter = next(l for m, l, _ in scale if m == next_min)
    return letter, round(next_min - p, 2)


# -------------------------------------------------------------- SGPA / CGPA
def calculate_sgpa(courses):
    """courses: list of (credits, grade_points) tuples."""
    if not courses:
        raise ValueError("Enter at least one course.")
    total_credits = 0.0
    total = 0.0
    for credits, gp in courses:
        if credits <= 0:
            raise ValueError("Credits must be positive.")
        _check_gp(gp)
        total_credits += credits
        total += credits * gp
    return total / total_credits


def updated_cgpa(current_cgpa, credits_done, sgpa, sem_credits):
    _check_gp(current_cgpa)
    _check_gp(sgpa)
    if credits_done < 0 or sem_credits <= 0:
        raise ValueError("Credits must be positive.")
    total = credits_done + sem_credits
    return (current_cgpa * credits_done + sgpa * sem_credits) / total


def required_sgpa(current_cgpa, credits_done, sem_credits, target_cgpa):
    """Return (status, required_sgpa). status: secured/possible/impossible."""
    _check_gp(current_cgpa)
    _check_gp(target_cgpa)
    if credits_done < 0 or sem_credits <= 0:
        raise ValueError("Credits must be positive.")
    need = (target_cgpa * (credits_done + sem_credits)
            - current_cgpa * credits_done) / sem_credits
    if need <= 0:
        return "secured", 0.0
    if need > 10:
        return "impossible", need
    return "possible", need


# --------------------------------------------------------------------- CLI
def _ask_float(prompt, lo=None, hi=None, allow_blank=False):
    while True:
        raw = input(prompt).strip()
        if raw == "" and allow_blank:
            return None
        try:
            v = float(raw)
        except ValueError:
            print("  Please enter a number.")
            continue
        if (lo is not None and v < lo) or (hi is not None and v > hi):
            print(f"  Value must be between {lo} and {hi}.")
            continue
        return v


def _fmt(x):
    return f"{x:.2f}".rstrip("0").rstrip(".")


def enter_course():
    """Interactively build and validate a course dictionary."""
    while True:
        course = {}
        n = int(_ask_float("How many components? ", 1))
        for i in range(1, n + 1):
            name = input(f"Component {i} name: ").strip() or f"Comp{i}"
            weight = _ask_float("  Weight (% of course): ", 0.0001, 100)
            mx = _ask_float("  Maximum marks: ", 0.0001)
            sc = _ask_float("  Marks scored (blank if pending): ", 0, mx, True)
            course[name] = {"weight": weight, "max": mx, "scored": sc}
        try:
            validate_components(course)
            return course
        except ValueError as e:
            print(f"\n  Invalid course data: {e}\n  Let's enter it again.\n")


def show_standing(course):
    earned, completed, pending = weighted_progress(course)
    print(f"\nPoints secured : {_fmt(earned)} / {_fmt(completed)} completed weight")
    if completed:
        cur = current_percentage(course)
        letter, gp = grade_from_percentage(cur)
        print(f"Current standing: {_fmt(cur)}%  ->  grade {letter} ({gp} points)")
        nxt = points_to_next_grade(cur)
        if nxt:
            print(f"Next grade {nxt[0]} needs {_fmt(nxt[1])} more percentage points.")
    else:
        print("No component graded yet.")
    print(f"Pending weight : {_fmt(pending)}")


def menu_projection(course):
    expected = {}
    for n, c in course.items():
        if c["scored"] is None:
            expected[n] = _ask_float(f"Expected % in {n}: ", 0, 100)
    final = projected_percentage(course, expected)
    letter, gp = grade_from_percentage(final)
    print(f"\nProjected final: {_fmt(final)}%  ->  grade {letter} ({gp} points)")


def menu_target(course):
    target = _ask_float("Target percentage: ", 0, 100)
    status, avg = required_average_on_pending(course, target)
    if status == "complete":
        print("\nAll components are complete - nothing left to plan.")
    elif status == "secured":
        print("\nTarget is already secured. You will reach it even with 0 in the rest!")
    elif status == "impossible":
        print(f"\nImpossible: you would need {_fmt(avg)}% in the pending components.")
    else:
        print(f"\nPossible: you need an average of {_fmt(avg)}% in pending components.")
        _, needed = marks_needed_per_component(course, target)
        for n, m in needed.items():
            print(f"  {n}: at least {_fmt(m)} / {_fmt(course[n]['max'])}")


def menu_buffer(course):
    target = _ask_float("Target percentage: ", 0, 100)
    buffer, lose = marks_you_can_lose(course, target)
    if buffer < 0:
        print("\nTarget can no longer be reached.")
        return
    print(f"\nSafety buffer: {_fmt(buffer)} overall points can still be lost.")
    for n, m in lose.items():
        print(f"  In {n} alone you can lose up to {_fmt(m)} / {_fmt(course[n]['max'])} marks.")


def menu_sgpa():
    n = int(_ask_float("Number of courses: ", 1))
    courses = []
    for i in range(1, n + 1):
        cr = _ask_float(f"Course {i} credits: ", 0.0001)
        pct = _ask_float(f"Course {i} final percentage: ", 0, 100)
        letter, gp = grade_from_percentage(pct)
        print(f"  -> {letter} ({gp} points)")
        courses.append((cr, gp))
    sgpa = calculate_sgpa(courses)
    print(f"\nSGPA = {sgpa:.2f}")
    if input("Update CGPA too? (y/n): ").strip().lower() == "y":
        cg = _ask_float("Current CGPA: ", 0, 10)
        done = _ask_float("Credits completed so far: ", 0)
        new = updated_cgpa(cg, done, sgpa, sum(c for c, _ in courses))
        print(f"Updated CGPA = {new:.2f}")


def menu_required_sgpa():
    cg = _ask_float("Current CGPA: ", 0, 10)
    done = _ask_float("Credits completed: ", 0)
    sem = _ask_float("This semester's credits: ", 0.0001)
    target = _ask_float("Target CGPA: ", 0, 10)
    status, need = required_sgpa(cg, done, sem, target)
    if status == "secured":
        print("\nTarget CGPA is already secured.")
    elif status == "impossible":
        print(f"\nImpossible: you would need an SGPA of {need:.2f} (above 10).")
    else:
        print(f"\nYou need an SGPA of {need:.2f} this semester.")


def main():
    print("=== SMART MARKS AND GPA PLANNER ===")
    course = None
    while True:
        print("\n1. Enter / change course   2. Current standing")
        print("3. Final projection        4. Target planner")
        print("5. Safety buffer           6. SGPA / CGPA")
        print("7. Required SGPA           0. Exit")
        choice = input("Choose: ").strip()
        try:
            if choice == "0":
                print("Bye!")
                break
            elif choice == "1":
                course = enter_course()
            elif choice == "6":
                menu_sgpa()
            elif choice == "7":
                menu_required_sgpa()
            elif choice in {"2", "3", "4", "5"}:
                if course is None:
                    print("Please enter a course first (option 1).")
                    continue
                {"2": show_standing, "3": menu_projection,
                 "4": menu_target, "5": menu_buffer}[choice](course)
            else:
                print("Invalid choice.")
        except ValueError as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    main()
