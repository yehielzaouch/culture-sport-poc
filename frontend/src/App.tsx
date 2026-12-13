import { useEffect, useState, useRef } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bookmark, BookmarkPlus, SearchX } from "lucide-react";
import supportLogo from "./assets/support-logo.svg";
import { savedOptions } from "./features/saved-queries/api";
import { SavedQueriesPanel } from "./features/saved-queries/SavedQueriesPanel";
import { SaveQueryDialog } from "./features/saved-queries/SaveQueryDialog";
import { ResultsTable } from "./features/support-requests/ResultsTable";
import { SearchFilters } from "./features/support-requests/SearchFilters";
import { AISearchBar } from "./features/ai-search/AISearchBar";
import { useSmartSearch } from "./features/ai-search/api";
import { TablePagination } from "./features/support-requests/TablePagination";
import { useSearchState } from "./features/support-requests/useSearchState";
import { criteria } from "./lib/labels";
import { LoadError } from "./lib/LoadError";

export default function App() {
  const client = useQueryClient();
  const saved = useQuery(savedOptions);
  const { draft, setDraft, params, results, apply, sort, dirty, changePage, changeSize } =
    useSearchState();
  const smart = useSmartSearch(apply);
  const [dialog, setDialog] = useState<"save" | "list" | null>(null);
  const [notice, setNotice] = useState("");
  const resultTitle = useRef<HTMLHeadingElement>(null);
  function focusResults() {
    resultTitle.current?.focus({ preventScroll: true });
    resultTitle.current?.scrollIntoView?.({ block: "start" });
  }
  useEffect(() => {
    if (!notice) return;
    const timer = window.setTimeout(() => setNotice(""), 3500);
    return () => window.clearTimeout(timer);
  }, [notice]);
  const close = () => setDialog(null);
  const refresh = () => {
    // A pending first load can otherwise satisfy invalidation with a pre-write list.
    void client.cancelQueries(savedOptions).then(() => client.invalidateQueries(savedOptions));
  };
  const data = results.isError ? undefined : results.data;
  const count = saved.isSuccess ? saved.data.length : 0;
  return (
    <>
      <header className="masthead">
        <div className="container-app flex items-center justify-between gap-3">
          <div className="brand flex items-center">
            <img src={supportLogo} width={48} height={36} alt="" />
            <strong>מערכת תמיכות</strong>
            <span>מינהל התרבות והספורט</span>
          </div>
          <button aria-haspopup="dialog" onClick={() => setDialog("list")}>
            <Bookmark />
            חיפושים שמורים{count > 0 && <span className="counter">{count}</span>}
          </button>
        </div>
      </header>
      <main className="container-app">
        <h1>חיפוש בקשות תמיכה</h1>
        <SearchFilters
          draft={draft}
          onChange={(next) => {
            smart.cancel();
            setDraft(next);
          }}
          onReset={() => {
            smart.cancel(true);
            apply({});
          }}
          onApply={(filters) => {
            smart.cancel();
            apply(filters);
            if (window.matchMedia?.("(max-width: 540px)").matches) focusResults();
          }}
        >
          <AISearchBar smart={smart} />
        </SearchFilters>
        <section
          className="card results"
          aria-labelledby="result-title"
          aria-busy={results.isFetching}
        >
          <div className="toolbar flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2">
              <h2 id="result-title" ref={resultTitle} tabIndex={-1} aria-live="polite">
                {data ? (data.total === 1 ? "תוצאה אחת" : data.total + " תוצאות") : "תוצאות החיפוש"}
              </h2>
              {criteria(params.filters).map((label) => (
                <span className="chip" key={label}>
                  {label}
                </span>
              ))}
            </div>
            <button
              className="outline-btn"
              aria-haspopup="dialog"
              disabled={!data || dirty || results.isFetching || smart.pending}
              onClick={() => setDialog("save")}
            >
              <BookmarkPlus />
              שמירת חיפוש
            </button>
          </div>
          {dirty && (
            <p className="hint" role="status">
              המסננים השתנו. יש לבצע חיפוש כדי לעדכן את התוצאות לפני השמירה.
            </p>
          )}
          {results.isError ? (
            <LoadError subject="הבקשות" retry={() => results.refetch()} />
          ) : !data ? (
            <div className="feedback" role="status">
              טוען בקשות…
            </div>
          ) : !data.total ? (
            <div className="feedback">
              <SearchX size={32} />
              לא נמצאו בקשות התואמות לתנאי החיפוש
              <button
                onClick={() => {
                  smart.cancel(true);
                  apply({});
                  focusResults();
                }}
              >
                איפוס מסננים
              </button>
            </div>
          ) : (
            <>
              <ResultsTable
                key={data.page + "-" + data.page_size + "-" + params.sort_by + params.sort_order}
                items={data.items}
                params={params}
                sort={(field) => {
                  smart.cancel();
                  sort(field);
                  focusResults();
                }}
              />
              <TablePagination
                data={data}
                changeSize={(size) => {
                  smart.cancel();
                  changeSize(size);
                  focusResults();
                }}
                changePage={(page) => {
                  smart.cancel();
                  changePage(page);
                  focusResults();
                }}
              />
            </>
          )}
        </section>
        {saved.isError && <LoadError subject="החיפושים השמורים" retry={() => saved.refetch()} />}
        <div role="status" className={notice ? "notice" : undefined}>
          {notice}
        </div>
      </main>
      {dialog === "save" && (
        <SaveQueryDialog
          filters={params.filters}
          close={close}
          onSaved={() => {
            close();
            refresh();
            setNotice("החיפוש נשמר בהצלחה");
          }}
        />
      )}
      {dialog === "list" && (
        <SavedQueriesPanel
          close={close}
          refresh={refresh}
          replay={(filters) => {
            close();
            smart.cancel(true);
            apply(filters, true);
          }}
        />
      )}
    </>
  );
}
