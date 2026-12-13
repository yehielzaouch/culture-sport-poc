import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { ApiError } from "../../lib/apiClient";
import { Dialog } from "../../lib/Dialog";
import { summary } from "../../lib/labels";
import type { Filters } from "../support-requests/types";
import { saveQuery } from "./api";

type Props = { filters: Filters; close: () => void; onSaved: () => void };
export function SaveQueryDialog({ filters, close, onSaved }: Props) {
  const [name, setName] = useState("");
  const [attempted, setAttempted] = useState(false);
  const save = useMutation({ mutationFn: saveQuery, onSuccess: onSaved });
  const trimmed = name.trim();
  const invalid = !trimmed || Array.from(trimmed).length > 100 || trimmed.includes("\0");
  return (
    <Dialog title="שמירת חיפוש" close={close} busy={save.isPending}>
      <p>{summary(filters)}</p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          setAttempted(true);
          if (!invalid && !save.isPending) save.mutate({ name: trimmed, filters });
        }}
      >
        <label>
          שם החיפוש
          <input
            data-initial-focus
            value={name}
            disabled={save.isPending}
            aria-invalid={attempted && invalid}
            aria-describedby="name-hint"
            onChange={(e) => {
              setName(e.target.value);
              save.reset();
            }}
          />
        </label>
        <p id="name-hint" className="muted">
          החיפוש יהיה משותף לכל המשתמשים.
        </p>
        {attempted && invalid && <p role="alert">יש להזין שם תקין באורך של 1 עד 100 תווים.</p>}
        {save.isError && (
          <p role="alert">
            {save.error instanceof ApiError && save.error.status === 422
              ? save.error.message
              : "לא ניתן לשמור את החיפוש כרגע."}
          </p>
        )}
        <div className="flex gap-2 mt-5">
          <button className="primary" disabled={save.isPending}>
            {save.isPending ? "שומר…" : "שמירה"}
          </button>
          <button type="button" disabled={save.isPending} onClick={close}>
            ביטול
          </button>
        </div>
      </form>
    </Dialog>
  );
}
