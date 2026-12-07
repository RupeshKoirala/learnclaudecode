"""Tidepool: a tiny stock ledger used as the sample codebase for the hooks."""


def add_stock(ledger, item, quantity):
    """Return a new ledger with `quantity` more of `item`."""
    if quantity <= 0:
        raise ValueError("quantity must be positive")
    updated = dict(ledger)
    updated[item] = updated.get(item, 0) + quantity
    return updated


def remove_stock(ledger, item, quantity):
    """Return a new ledger with `quantity` fewer of `item`."""
    available = ledger.get(item, 0)
    if quantity <= 0 or quantity > available:
        raise ValueError("cannot remove %d of %s (have %d)" % (quantity, item, available))
    updated = dict(ledger)
    updated[item] = available - quantity
    return updated


def low_stock(ledger, threshold=5):
    """Return the sorted names of items at or below `threshold`."""
    return sorted(name for name, count in ledger.items() if count <= threshold)
