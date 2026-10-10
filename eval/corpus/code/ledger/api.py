from decimal import Decimal

from ledger.store import Ledger

ledger = Ledger()


def post_entry(account: str, amount: str) -> dict:
    total = ledger.post(account, Decimal(amount))
    return {"account": account, "total": str(total)}


def get_balance(account: str) -> dict:
    return {"account": account, "balance": str(ledger.balance(account))}
