import { useQuery } from "@tanstack/react-query";
import { ChevronDown, RotateCcw, Search } from "lucide-react";
import { filterOptions } from "./api";
import type { Filters } from "./types";
import { labels } from "../../lib/labels";
import { LoadError } from "../../lib/LoadError";

type Props = {
  children: React.ReactNode;
  onReset: () => void;
  draft: Filters;
  onChange: (draft: Filters) => void;
  onApply: (draft: Filters) => void;
};
export function SearchFilters({ draft, onChange, onApply, onReset, children }: Props) {
  const options = useQuery(filterOptions);
  const fields = [
    ["organization_type", "סוג הגוף המגיש", options.data?.organization_types],
    ["support_domain", "תחום התמיכה", options.data?.support_domains],
    ["status", "סטטוס הבקשה", options.data?.statuses],
    ["support_year", "שנת התמיכה", options.data?.support_years],
  ] as const;
  return (
    <section className="card filters" aria-labelledby="filter-heading">
      <h2 id="filter-heading">חיפוש לפי מסננים</h2>
      <form
        className="filter-grid"
        onSubmit={(event) => {
          event.preventDefault();
          onApply(draft);
        }}
      >
        {fields.map(([key, title, values]) => (
          <label key={key}>
            {title}
            <span className="select-box">
              <select
                disabled={!values}
                value={draft[key] ?? ""}
                onChange={(e) => {
                  const value = values?.find((item) => String(item) === e.target.value);
                  const next = { ...draft };
                  if (value === undefined) delete next[key];
                  else Object.assign(next, { [key]: value });
                  onChange(next);
                }}
              >
                <option value="">{key === "support_year" ? "כל השנים" : "הכל"}</option>
                {key === "support_year" &&
                  draft.support_year != null &&
                  !options.data?.support_years.includes(draft.support_year) && (
                    <option value={draft.support_year}>{draft.support_year}</option>
                  )}
                {values?.map((v) => (
                  <option value={v} key={v}>
                    {typeof v === "number" ? v : labels[v]}
                  </option>
                ))}
              </select>
              <ChevronDown aria-hidden="true" size={17} />
            </span>
          </label>
        ))}
        <div className="flex gap-2 actions">
          <button className="primary" disabled={!options.data}>
            <Search />
            חיפוש
          </button>
          <button type="button" onClick={onReset}>
            <RotateCcw />
            איפוס
          </button>
        </div>
      </form>
      {children}
      {options.isError && <LoadError retry={() => options.refetch()} subject="אפשרויות הסינון" />}
    </section>
  );
}
