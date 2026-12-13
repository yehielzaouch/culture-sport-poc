import { ArrowDown, ArrowUp, ArrowUpDown } from "lucide-react";
import { amount, submissionDate } from "../../lib/formatters";
import { labels } from "../../lib/labels";
import { StatusBadge } from "./StatusBadge";
import type { SupportRequest, SortField, SearchParams } from "./types";

type Props = { items: SupportRequest[]; params: SearchParams; sort: (field: SortField) => void };
export function ResultsTable({ items, params, sort }: Props) {
  function heading(field: SortField, title: string) {
    const active = field === params.sort_by;
    const ascending = params.sort_order === "asc";
    const Icon = active ? (ascending ? ArrowUp : ArrowDown) : ArrowUpDown;
    return (
      <th scope="col" aria-sort={active ? (ascending ? "ascending" : "descending") : undefined}>
        <button onClick={() => sort(field)}>
          {title}
          <Icon size={15} aria-hidden="true" />
        </button>
      </th>
    );
  }
  return (
    <div className="table-wrap" role="region" aria-label="טבלת בקשות תמיכה" tabIndex={0}>
      <table>
        <caption className="sr-only">בקשות תמיכה לפי תנאי החיפוש</caption>
        <thead>
          <tr>
            {heading("request_number", "מס׳ בקשה")}
            <th scope="col">שם הגוף</th>
            <th scope="col">סוג גוף</th>
            <th scope="col">תחום</th>
            {heading("support_year", "שנת תמיכה")}
            {heading("requested_amount", "סכום מבוקש")}
            <th scope="col">סכום מאושר</th>
            <th scope="col">סטטוס</th>
            {heading("submitted_at", "תאריך הגשה")}
          </tr>
        </thead>
        <tbody>
          {items.map((row) => (
            <tr key={row.id}>
              <td>
                <bdi dir="ltr">{row.request_number}</bdi>
              </td>
              <td className="org">{row.organization_name}</td>
              <td>{labels[row.organization_type]}</td>
              <td>{labels[row.support_domain]}</td>
              <td>{row.support_year}</td>
              <td>{amount(row.requested_amount)}</td>
              <td>{amount(row.approved_amount)}</td>
              <td>
                <StatusBadge status={row.status} />
              </td>
              <td>
                <time dateTime={row.submitted_at} dir="ltr">
                  {submissionDate(row.submitted_at)}
                </time>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
