import { Check, Clock3, FileText, X } from "lucide-react";
import { labels } from "../../lib/labels";
import type { Status } from "./types";
const icons = { approved: Check, rejected: X, under_review: Clock3, submitted: FileText };
export function StatusBadge({ status }: { status: Status }) {
  const Icon = icons[status];
  return (
    <span className={"badge " + status}>
      <Icon size={15} aria-hidden="true" />
      {labels[status]}
    </span>
  );
}
