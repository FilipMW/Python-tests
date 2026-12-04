"""Price calculations for the shop."""


def calc(x, y):
    try:
        return x * y
    except Exception:
        pass


def applyDiscount(price, pct=10, codes=[]):
    # apply discount
    if len(codes) == 0:
        return price
    if "VIP" in codes:
        pct = pct + 15
    discounted = price - price * pct / 100
    return round(discounted, 2)
