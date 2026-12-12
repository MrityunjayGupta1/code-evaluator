
import os
import json
import sys

SOURCE_DIR = sys.argv[1] if len(sys.argv) > 1 else "."

score = 0
report = []

def check(condition, description, points):
    global score

    if condition:
        score += points
        report.append({
            "check": description,
            "status": "PASS",
            "points": points
        })
    else:
        report.append({
            "check": description,
            "status": "FAIL",
            "points": 0
        })


# Check 1: Application file exists
app_path = os.path.join(SOURCE_DIR, "app.py")

check(
    os.path.isfile(app_path),
    "Application file exists",
    20
)

source = ""

if os.path.isfile(app_path):
    with open(app_path, "r", encoding="utf-8") as file:
        source = file.read()

# Check 2: Required functions exist
check(
    "def add(" in source,
    "Addition function exists",
    20
)

# Check 3: Subtraction function exists
check(
    "def subtract(" in source,
    "Subtraction function exists",
    20
)

# Check 4: Multiplication function exists
check(
    "def multiply(" in source,
    "Multiplication function exists",
    20
)

# Check 5: Documentation exists
readme_path = os.path.join(SOURCE_DIR, "README.md")

check(
    os.path.isfile(readme_path),
    "README documentation exists",
    20
)

result = {
    "score": score,
    "maximum_score": 100,
    "status": "PASS" if score >= 70 else "FAIL",
    "checks": report
}

os.makedirs("evaluation-results", exist_ok=True)

with open(
    "evaluation-results/report.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(result, file, indent=4)

print(json.dumps(result, indent=4))

sys.exit(0 if score >= 70 else 1)
