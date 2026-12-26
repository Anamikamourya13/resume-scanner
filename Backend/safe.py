import socket, ipaddress, requests
from urllib.parse import urlparse, urljoin

def is_safe(url):
    """localhost aur server ke internal address block karta hai."""
    try:
        p = urlparse(url)
        if p.scheme not in ("http", "https") or not p.hostname:
            return False
        ips = socket.getaddrinfo(p.hostname, None)
        return all(ipaddress.ip_address(i[4][0]).is_global for i in ips)
    except (socket.gaierror, ValueError):
        return False

def host_in(url, domains):
    host = urlparse(url).hostname or ""
    return any(host == d or host.endswith("." + d) for d in domains)

def safe_get(url, allowed=None, timeout=45):
    """Har redirect check karta hai. Return: (status, html, final_url)."""
    for _ in range(5):
        if not is_safe(url) or (allowed and not host_in(url, allowed)):
            raise requests.RequestException("blocked link")
        with requests.get(url, timeout=timeout, allow_redirects=False, stream=True) as r:
            if r.is_redirect:
                url = urljoin(url, r.headers["location"])
                continue
            body = next(r.iter_content(300_000), b"").decode(errors="ignore")
            return r.status_code, body, url
    raise requests.RequestException("too many redirects")
