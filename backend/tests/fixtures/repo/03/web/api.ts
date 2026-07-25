export interface Balance {
  account: string;
  balance: string;
}

export class LedgerApi {
  constructor(private base: string) {}

  async balance(account: string): Promise<Balance> {
    const res = await fetch(`${this.base}/balance/${account}`);
    if (!res.ok) throw new Error(`balance failed: ${res.status}`);
    return res.json();
  }
}
