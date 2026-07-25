export interface Balance {
  account: string;
  balance: string;
}

export const fetchBalance = async (base: string, account: string): Promise<Balance> => {
  const res = await fetch(`${base}/balance/${account}`);
  if (!res.ok) throw new Error(`balance failed: ${res.status}`);
  return res.json();
};
