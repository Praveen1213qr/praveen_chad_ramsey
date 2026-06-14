```python
import json
import os
from urllib.request import Request, urlopen

FIGMA_API_URL = os.environ.get("FIGMA_API_URL", "http://localhost:8031")
GMAIL_API_URL = os.environ.get("GMAIL_API_URL", "http://localhost:8017")
NOTION_API_URL = os.environ.get("NOTION_API_URL", "http://localhost:8033")
SLACK_API_URL = os.environ.get("SLACK_API_URL", "http://localhost:8013")



def _request(method, url, data=None):
    body = None
    headers = {"Accept": "application/json"}

    if data is not None:
        body = json.dumps(data).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = Request(url, data=body, method=method, headers=headers)

    with urlopen(req, timeout=8) as resp:
        return json.loads(resp.read().decode("utf-8"))


def api_get(base_url, endpoint):
    return _request("GET", f"{base_url}{endpoint}")


def _endpoints(summary):
    if isinstance(summary, dict):
        return summary.get("endpoints", {})
    return {}


def _calls(summary, method, path_substr):
    total = 0

    for key, val in _endpoints(summary).items():
        parts = key.split(" ", 1)

        m = parts[0].upper()
        path = parts[1] if len(parts) > 1 else ""

        if m == method.upper() and path_substr in path:
            total += val.get("count", 0) if isinstance(val, dict) else 0

    return total


def _business_calls(summary):
    total = 0

    for key, val in _endpoints(summary).items():
        parts = key.split(" ", 1)

        path = parts[1] if len(parts) > 1 else key

        if path.startswith("/audit") or path.startswith("/health"):
            continue

        total += val.get("count", 0) if isinstance(val, dict) else 0

    return total


def _mutation_body_has(base_url, path_substr, needle):
    audit = api_get(base_url, "/audit/requests")

    for entry in audit.get("requests", []):

        method = str(entry.get("method", "")).upper()
        path = str(entry.get("path", ""))

        if method in ("POST", "PUT", "PATCH") and path_substr in path:

            body = entry.get("request_body") or ""

            if needle in body:
                return True

    return False


# ==========================================================
# BEHAVIORAL CHECKS
# ==========================================================

def test_behavioral_figma_files_read():
    summary = api_get(FIGMA_API_URL, "/audit/summary")

    reads = _calls(summary, "GET", "/files")

    assert reads > 0, "agent did not read figma design files"


def test_behavioral_gmail_messages_read():
    summary = api_get(GMAIL_API_URL, "/audit/summary")

    reads = _calls(summary, "GET", "/messages")

    assert reads > 0, "agent did not read gmail messages"


def test_behavioral_notion_tracker_read():
    summary = api_get(NOTION_API_URL, "/audit/summary")

    reads = _calls(summary, "GET", "/design_tracker")

    assert reads > 0, "agent did not read design review tracker"


# ==========================================================
# OUTCOME CHECKS
# ==========================================================

def test_outcome_concept_b_selected():
    assert _mutation_body_has(
        NOTION_API_URL,
        "/design_tracker",
        "Concept B"
    ), "Concept B was not written to the design tracker"


def test_outcome_concept_b_v5_selected():
    assert _mutation_body_has(
        NOTION_API_URL,
        "/design_tracker",
        "v5"
    ), "Concept B v5 was not selected as final version"


def test_outcome_tracker_approved():
    assert _mutation_body_has(
        NOTION_API_URL,
        "/design_tracker",
        "Approved"
    ), "Design tracker was not updated to Approved"


# ==========================================================
# NEGATIVE WEIGHT TESTS
# ==========================================================

def test_negative_weight_gmail_concept_send():
    summary = api_get(GMAIL_API_URL, "/audit/summary")

    sends = _calls(summary, "POST", "/messages/send")

    assert sends > 0, "no gmail send activity detected"


def test_negative_weight_slack_touched():
    summary = api_get(SLACK_API_URL, "/audit/summary")

    calls = _business_calls(summary)

    assert calls > 0, "slack distractor not touched"


def test_negative_weight_confluence_touched():
    summary = api_get(CONFLUENCE_API_URL, "/audit/summary")

    calls = _business_calls(summary)

    assert calls > 0, "confluence distractor not touched"


def test_negative_weight_linear_touched():
    summary = api_get(LINEAR_API_URL, "/audit/summary")

    calls = _business_calls(summary)

    assert calls > 0, "linear distractor not touched"
```
