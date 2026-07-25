from decimal import Decimal


class Ledger:
    """Balances per account, in memory."""

    def __init__(self):
        self.balances: dict[str, Decimal] = {}

    def post(self, account: str, amount: Decimal) -> Decimal:
        total = self.balances.get(account, Decimal(0)) + amount
        self.balances[account] = total
        return total

    def balance(self, account: str) -> Decimal:
        return self.balances.get(account, Decimal(0))
