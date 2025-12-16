# Problem Set Generator
Python script that builds printable addition or subtraction worksheets with one missing number in each equation. Problems are rendered to LaTeX via PyLaTeX and compiled to PDF along with an answer key.

## Requirements
- Python 3
- A LaTeX engine with `pdflatex` on your PATH (e.g., TeX Live, MacTeX)

## Setup
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage
Run the generator from the project root:
```bash
python problem_set_generator.py [-h] [--min MIN_VALUE] [--max MAX_VALUE] [--allow-zero] [--no-zero] [-n NUM_PROBLEMS] [--out OUT] [--op {add,sub}] [--blank-location {1,2,3}]
                                [--random-seed RANDOM_SEED] [--vertical]

Generate subtraction worksheets with missing numbers (PDF via LaTeX).

optional arguments:
  -h, --help            show this help message and exit
  --min MIN_VALUE       Minimum number value (default: 0)
  --max MAX_VALUE       Maximum number value (default: 9)
  --allow-zero          Allow zero in problems (default)
  --no-zero             Disallow zero in problems
  -n NUM_PROBLEMS, --num-problems NUM_PROBLEMS
                        Number of problems to generate (default: 20)
  --out OUT             Output PDF base name (default: {operation}_missing_number)
  --op {add,sub}        Problem type: add or sub (default: sub)
  --blank-location {1,2,3}
                        Location for blanks (1,2 or 3). If not set, it is uniformly distributed.
  --random-seed RANDOM_SEED
                        Random seed
  --vertical            Render problems stacked vertically (column subtraction/addition).
```





The script writes `NAME.pdf` and `NAME.tex` in the current directory and prints the chosen base name when done.

## Examples
- 20 subtraction problems within 0–9 (default settings):
  ```bash
  python problem_set_generator.py --op sub --out subtraction_missing_number
  ```
- 10 addition problems in the range 1–20, no zeros, blank always in the result (position 3), rendered vertically:
  ```bash
  python problem_set_generator.py --op add --min 1 --max 20 --no-zero \
    -n 10 --blank-location 3 --vertical --out add_missing_number
  ```
- Reproducible subtraction sheet with a fixed seed, random location for blank:
  ```bash
  python problem_set_generator.py --op sub -n 20 --random-seed 13 --out practice_set
  ```
