export const AXIS_LIMIT = 1_000_000;

export type AxisResult = { ok: true; value: number } | { ok: false; error: string };

/** Lê um valor de eixo digitado. Aceita sinal e decimal com vírgula ou ponto. */
export function parseAxis(text: string): AxisResult {
  const clean = text.trim().replace("−", "-");
  if (!clean) return { ok: false, error: "Informe um número." };
  if (!/^[+-]?(\d+([.,]\d*)?|[.,]\d+)$/.test(clean)) {
    return { ok: false, error: "Use só números, como -1,25." };
  }
  const value = Number(clean.replace(",", "."));
  if (Math.abs(value) > AXIS_LIMIT) return { ok: false, error: "O limite é 1.000.000." };
  return { ok: true, value: value === 0 ? 0 : value };
}

const axis = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 10, useGrouping: false });
export const formatAxis = (value: number) => axis.format(value === 0 ? 0 : value);

/** Evita restos de ponto flutuante, como 0,1 + 0,2. */
export const tidy = (value: number) => {
  const rounded = Number(value.toFixed(6));
  return rounded === 0 ? 0 : rounded;
};

const date = new Intl.DateTimeFormat("pt-BR", { dateStyle: "short", timeStyle: "short" });
export const formatDate = (iso: string) => date.format(new Date(iso));

const relative = new Intl.RelativeTimeFormat("pt-BR", { numeric: "auto" });
export function formatAgo(iso: string, now = Date.now()): string {
  const seconds = Math.round((new Date(iso).getTime() - now) / 1000);
  if (seconds > -60) return "agora";
  if (seconds > -3600) return relative.format(Math.ceil(seconds / 60), "minute");
  if (seconds > -86400) return relative.format(Math.ceil(seconds / 3600), "hour");
  if (seconds > -86400 * 30) return relative.format(Math.ceil(seconds / 86400), "day");
  return formatDate(iso);
}

export const formatPercent = (value: number) =>
  value.toLocaleString("pt-BR", { style: "percent", maximumFractionDigits: 0 });

export const formatSize = (bytes: number) =>
  bytes < 1024 * 1024
    ? `${Math.ceil(bytes / 1024)} KB`
    : `${(bytes / 1024 / 1024).toLocaleString("pt-BR", { maximumFractionDigits: 1 })} MB`;

export const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`;

/** Menor limite "redondo" (1, 2 ou 5 × 10ⁿ) que comporta o valor com folga. */
export function niceLimit(value: number): number {
  const target = Math.max(Math.abs(value) * 1.15, 1);
  const base = 10 ** Math.floor(Math.log10(target));
  return ([1, 2, 5, 10].find((m) => m * base >= target) ?? 10) * base;
}
