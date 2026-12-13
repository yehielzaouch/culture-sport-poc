export type OrganizationType =
  "nonprofit" | "local_authority" | "association" | "cultural_institution";
export type Domain = "culture" | "sport" | "museums" | "libraries";
export type Status = "submitted" | "under_review" | "approved" | "rejected";
export type Filters = {
  organization_type?: OrganizationType;
  support_domain?: Domain;
  status?: Status;
  support_year?: number;
};
export type Options = {
  organization_types: OrganizationType[];
  support_domains: Domain[];
  statuses: Status[];
  support_years: number[];
};
export type SortField = "submitted_at" | "support_year" | "request_number" | "requested_amount";
export type SearchParams = {
  filters: Filters;
  page: number;
  page_size: number;
  sort_by: SortField;
  sort_order: "asc" | "desc";
};
export type SupportRequest = Required<Filters> & {
  id: number;
  request_number: string;
  organization_name: string;
  requested_amount: string;
  approved_amount: string | null;
  submitted_at: string;
};
export type RequestPage = {
  items: SupportRequest[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
};
