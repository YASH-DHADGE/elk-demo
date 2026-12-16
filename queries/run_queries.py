"""Run every query in dev-tools-queries.es and save the responses to results.txt."""
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ES = "http://localhost:9200"
HERE = Path(__file__).parent
REQUEST_LINE = re.compile(r"^(GET|POST)\s+(\S+)\s*$")


def parse(text):
    """Return a list of (title, method, path, body) from Dev Tools syntax."""
    queries, title, current = [], "", None
    for line in text.splitlines():
        match = REQUEST_LINE.match(line)
        if line.startswith("#"):
            current = None
            if re.match(r"# Q\d+\.", line):
                title = line[2:]
        elif match:
            current = [title, match.group(1), match.group(2), []]
            queries.append(current)
        elif current and line.strip():
            current[3].append(line)
    return [(t, m, p, "\n".join(b)) for t, m, p, b in queries]


def run(method, path, body):
    request = urllib.request.Request(
        f"{ES}/{path}", method=method, data=body.encode() if body else None,
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=60) as response:
        text = response.read().decode()
    try:
        return json.dumps(json.loads(text), indent=2)
    except json.JSONDecodeError:  # ES|QL with format=txt
        return text


def main():
    output, failed = [], 0
    for title, method, path, body in parse((HERE / "dev-tools-queries.es").read_text(encoding="utf-8")):
        try:
            result, status = run(method, path, body), "OK"
        except urllib.error.HTTPError as error:
            result, status = error.read().decode(), f"FAILED ({error.code})"
            failed += 1
        except urllib.error.URLError as error:
            sys.exit(f"Cannot reach Elasticsearch at {ES}: {error.reason}")
        print(f"{status:12} {title}")
        output.append(f"### {title}\n{method} {path}\n{body}\n\n--- response ---\n{result}\n")
    (HERE / "results.txt").write_text("\n".join(output), encoding="utf-8")
    print(f"\nResponses saved to {HERE / 'results.txt'}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
