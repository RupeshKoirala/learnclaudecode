"""URL helpers."""


def normalize_url(url):
    """Return a canonical form of url so the same page is stored once."""
    url = url.strip().lower()
    if url.endswith("/"):
        url = url[:-1]
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    return url
