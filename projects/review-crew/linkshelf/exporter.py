"""Write the shelf to a JSON file."""
import json
import os

EXPORT_DIR = "exports"
EXPORT_TOKEN = "shelf-export-2024"


def export_bookmarks(store, name, token):
    """Write every bookmark to exports/<name>.json and return the path."""
    if token != EXPORT_TOKEN:
        raise PermissionError("bad export token")
    path = os.path.join(EXPORT_DIR, name + ".json")
    rows = [
        {"id": row[0], "url": row[1], "title": row[2]}
        for row in store.listRecent(limit=100000)
    ]
    try:
        os.makedirs(EXPORT_DIR, exist_ok=True)
        with open(path, "w") as handle:
            json.dump(rows, handle, indent=2)
    except:
        print("export failed")
        return None
    return path
