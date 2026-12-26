import re
from urllib.parse import urlparse
from pypdf import PdfReader
from safe import host_in
from skills import OFFICIAL, has_word, check_github, check_certificate
from projects import check_project

NOT_PROJECTS = OFFICIAL + ["github.com", "linkedin.com", "leetcode.com"]

def read_resume(file):
    reader = PdfReader(file)
    text = "\n".join(p.extract_text() or "" for p in reader.pages)
    links = re.findall(r"(?:https?://|github\.com/)[^\s)>,|]+", text)
    for page in reader.pages:
        for a in (page["/Annots"] if "/Annots" in page else []):
            obj = a.get_object()
            if "/A" in obj and "/URI" in obj["/A"]:
                links.append(str(obj["/A"]["/URI"]))
    links = [l if l.startswith("http") else "https://" + l for l in links]
    return text, list(dict.fromkeys(l.rstrip("./") for l in links))

def verify(file, jd_skills, name=""):
    text, links = read_resume(file)
    claimed = [s for s in jd_skills if has_word(s, text)]
    proof = {s: set() for s in claimed}
    warnings, users, certs, sites = [], [], [], []
    for link in links:
        if host_in(link, ["github.com"]):
            m = re.match(r"/([A-Za-z0-9-]+)", urlparse(link).path)
            if m:
                users.append(m.group(1))
        elif host_in(link, OFFICIAL):
            certs.append(link)
        elif urlparse(link).scheme in ("http", "https") and not host_in(link, NOT_PROJECTS):
            sites.append(link)

    if users:
        check_github(users[0], claimed, proof, warnings)
    for url in certs[:5]:
        check_certificate(url, name, claimed, proof, warnings)

    skills = []
    for s in jd_skills:
        if s not in claimed:
            status = "Missing"
        elif proof[s]:
            status = "Verified"
        elif users or certs:
            status = "Unverified"
        else:
            status = "Incomplete: proof link nahi hai"
        skills.append({"skill": s, "status": status, "proof": sorted(proof.get(s, []))})

    total = len(jd_skills) or 1
    return {"match_score": round(100 * len(claimed) / total),
            "verified_score": round(100 * sum(bool(v) for v in proof.values()) / total),
            "skills": skills,
            "projects": [check_project(u) for u in sites[:3]],
            "warnings": warnings}
