import { useRef, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Bookmark, Trash2 } from "lucide-react";
import { Dialog } from "../../lib/Dialog";
import { LoadError } from "../../lib/LoadError";
import { summary } from "../../lib/labels";
import { ApiError } from "../../lib/apiClient";
import type { Filters } from "../support-requests/types";
import { deleteQuery, savedOptions, type SavedQuery } from "./api";

type Props = { close: () => void; replay: (filters: Filters) => void; refresh: () => void };
export function SavedQueriesPanel({ close, replay, refresh }: Props) {
  const list = useQuery(savedOptions);
  const [selected, select] = useState<SavedQuery>();
  const [notice, setNotice] = useState("");
  const status = useRef<HTMLDivElement>(null);
  function finish(message: string) {
    select(undefined);
    setNotice(message);
    refresh();
    requestAnimationFrame(() => status.current?.focus());
  }
  const remove = useMutation({
    mutationFn: deleteQuery,
    onSuccess: () => finish("החיפוש נמחק בהצלחה"),
    onError: (error) => {
      if (error instanceof ApiError && error.status === 404) finish("החיפוש השמור כבר לא קיים.");
    },
  });
  return (
    <Dialog title="חיפושים שמורים" panel close={close} busy={remove.isPending}>
      <p className="muted">החיפושים משותפים לכל המשתמשים.</p>
      <div role="status" tabIndex={-1} ref={status}>
        {notice}
      </div>
      {list.isPending ? (
        <p role="status">טוען חיפושים…</p>
      ) : list.isError ? (
        <LoadError subject="החיפושים השמורים" retry={() => list.refetch()} />
      ) : !list.data.length ? (
        <div className="feedback">
          <Bookmark size={32} />
          <strong>טרם נשמרו חיפושים</strong>
          <p>לשמירת חיפוש יש לבחור ב״שמירת חיפוש״ מעל הטבלה.</p>
        </div>
      ) : (
        <ul>
          {list.data.map((item) => (
            <li key={item.id} className="saved-item">
              <button
                className="replay"
                disabled={remove.isPending}
                onClick={() => replay(item.filters)}
              >
                <bdi>{item.name}</bdi>
                <span>{summary(item.filters)}</span>
              </button>
              <button
                className="icon trash"
                aria-label={"מחיקת " + item.name}
                disabled={remove.isPending}
                onClick={() => {
                  remove.reset();
                  setNotice("");
                  select(item);
                }}
              >
                <Trash2 />
              </button>
            </li>
          ))}
        </ul>
      )}
      {selected && (
        <Dialog title="מחיקת חיפוש שמור" busy={remove.isPending} close={() => select(undefined)}>
          <p>
            למחוק את החיפוש ״<bdi>{selected.name}</bdi>״ עבור כל המשתמשים? בקשות התמיכה לא יימחקו.
          </p>
          <p className="muted">{summary(selected.filters)}</p>
          {remove.isError && <p role="alert">לא ניתן למחוק את החיפוש כרגע.</p>}
          <div className="flex gap-2">
            <button
              data-initial-focus
              disabled={remove.isPending}
              onClick={() => select(undefined)}
            >
              ביטול
            </button>
            <button
              className="danger"
              disabled={remove.isPending}
              onClick={() => remove.mutate(selected.id)}
            >
              מחיקה
            </button>
          </div>
        </Dialog>
      )}
    </Dialog>
  );
}
