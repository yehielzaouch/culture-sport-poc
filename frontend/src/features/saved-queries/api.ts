import { queryOptions } from "@tanstack/react-query";
import { request } from "../../lib/apiClient";
import type { Filters } from "../support-requests/types";
export type SavedQuery = { id: string; name: string; filters: Filters; created_at: string };
export const savedOptions = queryOptions({
  queryKey: ["saved-queries"],
  queryFn: ({ signal }) => request<SavedQuery[]>("/saved-queries", { signal }),
});
export function saveQuery(data: Pick<SavedQuery, "name" | "filters">) {
  return request<SavedQuery>("/saved-queries", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}
export function deleteQuery(id: string) {
  return request<void>("/saved-queries/" + encodeURIComponent(id), { method: "DELETE" });
}
