"""Find bookmarks that point at the same page."""
from linkshelf.urls import normalize_url


def find_duplicates(urls):
    """Return each normalized URL that appears more than once, in first-seen order."""
    seen = []
    duplicates = []
    for url in urls:
        normalized = normalize_url(url)
        if normalized in seen and normalized not in duplicates:
            duplicates.append(normalized)
        seen.append(normalized)
    return duplicates
