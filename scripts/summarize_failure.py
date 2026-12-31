import json
import os
import sys
import urllib.error
import urllib.request

LOG_PATH = sys.argv[1] if len(sys.argv) > 1 else "pytest.log"
API_KEY = os.environ.get("GEMINI_API_KEY")
MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")


def summarize(log: str) -> str:
    prompt = (
        "You are a CI assistant. Below is the output of a failed pytest run. "
        "In Hebrew, give 3-5 short bullet points: which test failed, the likely cause, "
        "and a suggested fix. Use only what appears in the log.\n\n" + log[-12000:]
    )
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", "x-goog-api-key": API_KEY},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.load(resp)
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except urllib.error.HTTPError as e:
        return f"Gemini request failed: HTTP {e.code}"
    except (KeyError, IndexError, ValueError) as e:
        return f"Unexpected response from Gemini: {e}"


def main() -> int:
    if not API_KEY:
        print("GEMINI_API_KEY is not set, skipping summary.")
        return 0
    with open(LOG_PATH, encoding="utf-8", errors="replace") as f:
        log = f.read()
    out = "## AI summary of failing tests\n\n" + summarize(log) + "\n"
    print(out)
    summary_file = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_file:
        with open(summary_file, "a", encoding="utf-8") as f:
            f.write(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())