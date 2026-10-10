from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


class Ledger:
    """Balances per account, in memory."""

    def __init__(self):
        self.balances: dict[str, Decimal] = {}

    def post(self, account: str, amount: Decimal) -> Decimal:
        total = self.balances.get(account, Decimal(0)) + amount
        # totals are money, keep them in cents
        self.balances[account] = total.quantize(CENT, rounding=ROUND_HALF_UP)
        return self.balances[account]

    def balance(self, account: str) -> Decimal:
        return self.balances.get(account, Decimal(0))
