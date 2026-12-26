import os, re, base64, requests
from safe import safe_get

OFFICIAL = ["coursera.org", "udemy.com", "credly.com", "hackerrank.com",
            "freecodecamp.org", "learn.microsoft.com"]

def has_word(word, text):
    p = rf"(?<![a-z0-9+#]){re.escape(word.lower())}(?![a-z0-9+#])"
    return re.search(p, text.lower()) is not None

def github_get(url):
    headers = {"Accept": "application/vnd.github+json"}
    if os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.getenv('GITHUB_TOKEN')}"
    try:
        r = requests.get(url, headers=headers, timeout=10)
        return r.json() if r.status_code == 200 else None
    except requests.RequestException:
        return None

def check_github(user, skills, proof, warnings):
    repos = github_get(f"https://api.github.com/users/{user}/repos?per_page=100&sort=pushed")
    if repos is None:
        warnings.append("GitHub check nahi ho paya (galat link ya API limit).")
        return False
    for repo in [r for r in repos if not r["fork"]][:10]:
        parts = [repo["name"], repo["description"] or "", *repo.get("topics", [])]
        parts += list(github_get(repo["languages_url"]) or {})
        for name in ("requirements.txt", "package.json"):
            f = github_get(f"https://api.github.com/repos/{repo['full_name']}/contents/{name}")
            if f:
                parts.append(base64.b64decode(f["content"]).decode(errors="ignore"))
        blob = " ".join(parts)
        for s in skills:
            if has_word(s, blob):
                proof[s].add(repo["html_url"])
    return True

def check_certificate(url, name, skills, proof, warnings):
    try:
        status, html, _ = safe_get(url, allowed=OFFICIAL, timeout=15)
    except requests.RequestException:
        warnings.append(f"Certificate link open nahi hua: {url}")
        return
    titles = " ".join(re.findall(r"<title[^>]*>(.*?)</title>", html, re.S | re.I))
    found = [s for s in skills if has_word(s, titles)]
    if status != 200 or not found or not name or name.lower() not in html.lower():
        warnings.append(f"Certificate manually check karein (naam/skill confirm nahi): {url}")
        return
    for s in found:
        proof[s].add(url)
