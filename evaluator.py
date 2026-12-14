
import json
import sys
import os
import urllib.request
import urllib.error

BASE_URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5000"

score = 0
report = []


def request_json(path, method="GET", data=None):
    url = BASE_URL.rstrip("/") + path

    headers = {"Content-Type": "application/json"}
    body = None

    if data is not None:
        body = json.dumps(data).encode("utf-8")

    request = urllib.request.Request(
        url,
        data=body,
        headers=headers,
        method=method
    )

    with urllib.request.urlopen(request, timeout=5) as response:
        return response.status, json.loads(response.read().decode("utf-8"))


def check(condition, description, points, details=""):
    global score

    if condition:
        score += points
        status = "PASS"
        earned = points
    else:
        status = "FAIL"
        earned = 0

    report.append({
        "check": description,
        "status": status,
        "points": earned,
        "maximum_points": points,
        "details": details
    })


# Check 1: Live application health
try:
    status, result = request_json("/health")

    check(
        status == 200 and result.get("status") == "running",
        "Live application health check",
        20,
        str(result)
    )
except Exception as error:
    check(False, "Live application health check", 20, str(error))


# Check 2: Addition
try:
    status, result = request_json(
        "/add", "POST", {"a": 10, "b": 5}
    )

    check(
        status == 200 and result.get("result") == 15,
        "Live addition test",
        20,
        str(result)
    )
except Exception as error:
    check(False, "Live addition test", 20, str(error))


# Check 3: Subtraction
try:
    status, result = request_json(
        "/subtract", "POST", {"a": 10, "b": 5}
    )

    check(
        status == 200 and result.get("result") == 5,
        "Live subtraction test",
        20,
        str(result)
    )
except Exception as error:
    check(False, "Live subtraction test", 20, str(error))


# Check 4: Multiplication
try:
    status, result = request_json(
        "/multiply", "POST", {"a": 10, "b": 5}
    )

    check(
        status == 200 and result.get("result") == 50,
        "Live multiplication test",
        20,
        str(result)
    )
except Exception as error:
    check(False, "Live multiplication test", 20, str(error))


# Check 5: Application version
try:
    status, result = request_json("/version")

    check(
        status == 200 and result.get("version") == "2.0",
        "Live application version test",
        20,
        str(result)
    )
except Exception as error:
    check(False, "Live application version test", 20, str(error))


# Generate report
result = {
    "score": score,
    "maximum_score": 100,
    "status": "PASS" if score >= 70 else "FAIL",
    "application_url": BASE_URL,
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
