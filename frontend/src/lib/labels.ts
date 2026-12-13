import type { Domain, Filters, OrganizationType, Status } from "../features/support-requests/types";
export const labels: Record<OrganizationType | Domain | Status, string> = {
  nonprofit: "עמותה",
  local_authority: "רשות מקומית",
  association: "אגודה",
  cultural_institution: "מוסד תרבות",
  culture: "תרבות",
  sport: "ספורט",
  museums: "מוזיאונים",
  libraries: "ספריות",
  submitted: "הוגשה",
  under_review: "בבדיקה",
  approved: "אושרה",
  rejected: "נדחתה",
};
export function criteria(f: Filters) {
  return [
    f.organization_type && labels[f.organization_type],
    f.support_domain && labels[f.support_domain],
    f.status && labels[f.status],
    f.support_year,
  ].filter(Boolean);
}
export function summary(f: Filters) {
  return criteria(f).join(" · ") || "כל הבקשות";
}
