from __future__ import annotations

import random
import argparse
from dataclasses import dataclass
from typing import List, Tuple, Literal, Optional

from pylatex import Document, Section, Tabular, NoEscape, Command
from pylatex.utils import escape_latex


BlankPos = Literal["A", "B", "C"]  # A - B = C


@dataclass(frozen=True)
class Problem:
    op: Literal["+", "-"]
    a: Optional[int]  # None means blank
    b: Optional[int]
    c: Optional[int]
    # store solution separately (always full ints)
    sol_a: int
    sol_b: int
    sol_c: int


def generate_subtraction_problem(
    *,
    min_value: int,
    max_value: int,
    allow_zero: bool = True,
    blank_weights: Tuple[int, int, int] = (1, 1, 1),  # (A blank, B blank, C blank)
) -> Problem:
    """
    Generates a valid subtraction equation a - b = c with one blank anywhere.
    Keeps results non-negative and within [min_value, max_value].
    """

    # Choose blank position with weights
    blank_pos: BlankPos = random.choices(["A", "B", "C"], weights=blank_weights, k=1)[0]

    # Generate a, b, c integers first, then blank one.
    # We want: a in range, b in range, c in range, and a >= b (non-negative c).
    # Easiest: pick a and b, compute c, re-sample until valid.
    # (This is fast for typical ranges.)

    while True:
        a = random.randint(min_value, max_value)
        b = random.randint(min_value, a)
        if not allow_zero and (a == 0 or b == 0):
            continue
        c = a - b
        if c < min_value or c > max_value:
            continue
        if not allow_zero and c == 0:
            continue
        break

    # Apply blank
    if blank_pos == "A":
        return Problem(op="-", a=None, b=b, c=c, sol_a=a, sol_b=b, sol_c=c)
    if blank_pos == "B":
        return Problem(op="-", a=a, b=None, c=c, sol_a=a, sol_b=b, sol_c=c)
    return Problem(op="-", a=a, b=b, c=None, sol_a=a, sol_b=b, sol_c=c)


def generate_addition_problem(
    *,
    min_value: int,
    max_value: int,
    allow_zero: bool = True,
    blank_weights: Tuple[int, int, int] = (1, 1, 1),
) -> Problem:
    """
    Generates a valid addition equation a + b = c with one blank anywhere.
    Ensures all values are within [min_value, max_value].
    """

    blank_pos: BlankPos = random.choices(["A", "B", "C"], weights=blank_weights, k=1)[0]

    while True:
        a = random.randint(min_value, max_value)
        b = random.randint(min_value, max_value - a)
        if not allow_zero and (a == 0 or b == 0):
            continue

        c = a + b
        if c < min_value or c > max_value:
            continue
        if not allow_zero and c == 0:
            continue
        break

    if blank_pos == "A":
        return Problem("+", None, b, c, a, b, c)
    if blank_pos == "B":
        return Problem("+", a, None, c, a, b, c)
    return Problem("+", a, b, None, a, b, c)


def generate_problem_set(
    *,
    n: int,
    min_value: int,
    max_value: int,
    unique: bool = True,
    allow_zero: bool = True,
    blank_weights: Tuple[int, int, int] = (1, 1, 1),
    problem_type: Literal["add", "sub"] = "add",
) -> List[Problem]:
    """
    Generates n problems; optionally enforces uniqueness on (sol_a, sol_b, blank_position inferred).
    """
    problems: List[Problem] = []
    seen = set()

    tries = 0
    while len(problems) < n:
        tries += 1
        if tries > n * 200:
            raise RuntimeError(
                "Too many retries; relax constraints or expand number range."
            )

        if problem_type == "add":
            p = generate_addition_problem(
                min_value=min_value,
                max_value=max_value,
                allow_zero=allow_zero,
                blank_weights=blank_weights,
            )
        else:
            p = generate_subtraction_problem(
                min_value=min_value,
                max_value=max_value,
                allow_zero=allow_zero,
                blank_weights=blank_weights,
            )

        # Determine which position is blank
        blank_pos = "A" if p.a is None else ("B" if p.b is None else "C")
        key = (p.op, p.sol_a, p.sol_b, blank_pos)

        if unique and key in seen:
            continue
        seen.add(key)
        problems.append(p)

    return problems


def fmt_cell(x: Optional[int]) -> str:
    """
    Render a number or a blank line in LaTeX.
    """
    if x is None:
        # Nice printable blank
        return r"\underline{\hspace{0.5cm}}"
    return str(x)


def fmt_problem(
    idx: int, p: Problem, vertical: bool = False, solution: bool = False
) -> str:

    if solution:
        a = fmt_cell(p.sol_a)
        b = fmt_cell(p.sol_b)
        c = fmt_cell(p.sol_c)
    else:
        a = fmt_cell(p.a)
        b = fmt_cell(p.b)
        c = fmt_cell(p.c)

    if vertical:
        # width of the number block; tweak to 1.6cm / 2.0cm for bigger ranges
        w = "1.6cm"

        # Right-aligned fixed-width boxes so the digits line up
        top = rf"\makebox[{w}][r]{{{a}}}"
        mid = rf"\makebox[{w}][r]{{{b}}}"
        bot = rf"\makebox[{w}][r]{{{c}}}"

        # Stack it using an array; keep it monospaced for consistent glyph widths
        return (
            r"\texttt{"
            rf"{{\small {idx}.}}\hspace{{0.6cm}}"
            r"$\begin{array}{r}"
            + top
            + r"\\"
            + rf"{p.op}\,"
            + mid
            + r"\\ \hline "
            + bot
            + r"\end{array}$"
            r"}"
            r"\vspace{0.2cm}"
        )
    else:
        return (
            r"\texttt{"
            f"{{\\small {idx}.}}.\\hspace{{.9cm}}{a} {p.op} {b} = {c}"
            r"}"
            r"\vspace{0.2cm}"
        )


def build_pdf(
    *,
    problems: List[Problem],
    pdf_basename: str,
    title: str,
    subtitle: str = "Find the missing number:",
    columns: int = 2,
    include_answer_key: bool = True,
    vertical: bool = False,
) -> None:
    """
    Creates <pdf_basename>.pdf via PyLaTeX, plus the .tex.
    """

    # Document setup
    doc = Document(documentclass="article")
    doc.preamble.append(
        NoEscape(r"\renewcommand{\normalsize}{\fontsize{16}{20}\selectfont}")
    )
    doc.preamble.append(NoEscape(r"\normalsize"))
    doc.preamble.append(
        NoEscape(r"\renewcommand{\Large}{\fontsize{24}{24}\selectfont}")
    )

    doc.preamble.append(Command("usepackage", "geometry"))
    doc.preamble.append(NoEscape(r"\geometry{margin=0.75in}"))
    doc.preamble.append(Command("usepackage", "amsmath"))
    doc.preamble.append(Command("usepackage", "multicol"))
    doc.preamble.append(Command("usepackage", "enumitem"))

    # Title block (simple, worksheet style)
    doc.append(NoEscape(r"\noindent"))
    doc.append(NoEscape(r"{\Large \textbf{" + escape_latex(title) + r"}}\\"))
    doc.append(NoEscape(r"\vspace{0.20cm}\\"))
    doc.append(NoEscape(r"\\"))
    # doc.append(NoEscape(r"\textit{" + escape_latex(subtitle) + r"}"))
    # doc.append(NoEscape(r"\vspace{0.4cm}\\"))
    # doc.append(NoEscape(r"\vspace{0.35cm}"))

    # Put problems in a table (like typical worksheets)
    # We'll make a two-column table where each cell is "i. a - b = c"
    rows = (len(problems) + columns - 1) // columns
    doc.append(NoEscape(r"\setlength{\tabcolsep}{1.5cm}"))
    # doc.append(NoEscape(r"\renewcommand{\arraystretch}{1.8}"))
    with doc.create(Tabular(" ".join(["l"] * columns))) as table:
        idx = 0
        for _r in range(rows):
            row_cells = []
            for _c in range(columns):
                if idx >= len(problems):
                    row_cells.append("")
                    continue
                p = problems[idx]
                idx += 1
                expr = fmt_problem(idx, p, vertical=vertical)
                row_cells.append(NoEscape(expr))
            table.add_row(row_cells)
    # doc.append(NoEscape(r"}"))
    if include_answer_key:
        doc.append(NoEscape(r"\newpage"))
        doc.append(NoEscape(r"{\Large \textbf{Answer Key}}\\"))
        doc.append(NoEscape(r"\vspace{0.35cm}"))

        # Answers in same layout, but fully filled
        rows = (len(problems) + columns - 1) // columns
        with doc.create(Tabular(" ".join(["l"] * columns))) as table:
            idx = 0
            for _r in range(rows):
                row_cells = []
                for _c in range(columns):
                    if idx >= len(problems):
                        row_cells.append("")
                        continue
                    p = problems[idx]
                    idx += 1
                    expr = fmt_problem(idx, p, vertical=vertical, solution=True)
                    row_cells.append(NoEscape(expr))
                table.add_row(row_cells)

    # Write .tex and compile PDF
    # clean_tex=False keeps the .tex file for inspection/editing if you want.
    doc.generate_pdf(pdf_basename, clean_tex=False, compiler="pdflatex")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate subtraction worksheets with missing numbers (PDF via LaTeX)."
    )

    parser.add_argument(
        "--min",
        dest="min_value",
        type=int,
        default=0,
        help="Minimum number value (default: 0)",
    )

    parser.add_argument(
        "--max",
        dest="max_value",
        type=int,
        default=9,
        help="Maximum number value (default: 9)",
    )

    parser.add_argument(
        "--allow-zero",
        dest="allow_zero",
        action="store_true",
        help="Allow zero in problems (default)",
    )

    parser.add_argument(
        "--no-zero",
        dest="allow_zero",
        action="store_false",
        help="Disallow zero in problems",
    )

    parser.set_defaults(allow_zero=True)

    parser.add_argument(
        "-n",
        "--num-problems",
        type=int,
        default=20,
        help="Number of problems to generate (default: 20)",
    )

    parser.add_argument(
        "--out",
        type=str,
        default=None,
        help="Output PDF base name (default: {operation}_missing_number)",
    )

    parser.add_argument(
        "--op",
        choices=["add", "sub"],
        default="sub",
        help="Problem type: add or sub (default: sub)",
    )

    parser.add_argument(
        "--blank-location",
        choices=["1", "2", "3"],
        default=None,
        help="Location for blanks (1,2 or 3). If not set, it is uniformly distributed.",
    )

    parser.add_argument(
        "--random-seed",
        default=None,
        help="Random seed",
    )

    parser.add_argument(
        "--vertical",
        action="store_true",
        help="Render problems stacked vertically (column subtraction/addition).",
    )

    return parser.parse_args()


if __name__ == "__main__":
    # --- CONFIG YOU CARE ABOUT ---
    args = parse_args()

    if args.out == None:
        args.out = f"{args.op}_missing_number"

    if args.random_seed is not None:
        random.seed(int(args.random_seed))

    min_v = args.min_value
    max_v = args.max_value

    if args.blank_location is not None:
        blank_weights = [0, 0, 0]
        blank_weights[int(args.blank_location) - 1] = 1
        blank_weights = tuple(blank_weights)
    else:
        blank_weights = (1, 1, 1)

    problems = generate_problem_set(
        n=args.num_problems,
        min_value=min_v,
        max_value=max_v,
        unique=True,
        allow_zero=args.allow_zero,
        blank_weights=blank_weights,
        problem_type=args.op,
    )

    if args.op == "add":
        title = "Addition Worksheet"
    else:
        title = "Subtraction Worksheet"

    build_pdf(
        problems=problems,
        pdf_basename=args.out,
        title=title,
        subtitle="Find the missing number:",
        columns=2,
        include_answer_key=True,
        vertical=args.vertical,
    )

    print(f"Wrote {args.out} (and .tex).")
