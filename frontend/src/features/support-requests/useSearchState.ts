import { useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { searchOptions } from "./api";
import type { Filters, SearchParams, SortField } from "./types";

export function useSearchState() {
  const client = useQueryClient();
  const [draft, setDraft] = useState<Filters>({});
  const [params, setParams] = useState<SearchParams>({
    filters: {},
    page: 1,
    page_size: 20,
    sort_by: "submitted_at",
    sort_order: "desc",
  });
  const results = useQuery(searchOptions(params));
  const dirty = (Object.keys({ ...draft, ...params.filters }) as (keyof Filters)[]).some(
    (key) => draft[key] !== params.filters[key],
  );
  const last = results.data?.total_pages;
  useEffect(() => {
    if (last && params.page > last) setParams((current) => ({ ...current, page: last }));
  }, [last, params.page]);

  function apply(filters: Filters, refresh = false) {
    const next = { ...params, page: 1, filters };
    setDraft(filters);
    if (refresh || results.isError)
      void client.invalidateQueries({ queryKey: searchOptions(next).queryKey, exact: true });
    setParams(next);
  }
  function sort(field: SortField) {
    setParams({
      ...params,
      page: 1,
      sort_by: field,
      sort_order: params.sort_by === field && params.sort_order === "asc" ? "desc" : "asc",
    });
  }
  return {
    draft,
    setDraft,
    dirty,
    params,
    results,
    apply,
    sort,
    changePage: (page: number) => setParams({ ...params, page }),
    changeSize: (page_size: number) => setParams({ ...params, page: 1, page_size }),
  };
}
