from legacy import first, to_int


def restock_needed(stock, minimum):
    return max(0, to_int(minimum) - to_int(stock))


def first_empty(stock):
    return first(name for name, count in stock.items() if to_int(count) <= 0)
