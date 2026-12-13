const currency = new Intl.NumberFormat("he-IL", {
  style: "currency",
  currency: "ILS",
  minimumFractionDigits: 0,
  maximumFractionDigits: 2,
});
const date = new Intl.DateTimeFormat("he-IL", {
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  timeZone: "UTC",
});
export function amount(value: string | null) {
  return value === null ? "—" : currency.format(Number(value));
}
export function submissionDate(value: string) {
  return date.format(new Date(value));
}
