import { queryOptions } from "@tanstack/react-query";
import { request } from "../../lib/apiClient";
import type { Options, RequestPage, SearchParams } from "./types";
export const filterOptions = queryOptions({
  queryKey: ["filter-options"],
  queryFn: ({ signal }) => request<Options>("/filter-options", { signal }),
});

export function searchOptions({ filters, ...paging }: SearchParams) {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries({ ...filters, ...paging })) {
    if (value != null) params.set(key, String(value));
  }
  params.sort();
  const query = params.toString();
  return queryOptions({
    queryKey: ["support-requests", query],
    queryFn: ({ signal }) => request<RequestPage>("/support-requests?" + query, { signal }),
  });
}
