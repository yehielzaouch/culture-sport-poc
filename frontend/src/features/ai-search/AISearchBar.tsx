import { useState } from "react";
import { ChevronDown, Sparkles, Search } from "lucide-react";
import { ApiError } from "../../lib/apiClient";
import type { useSmartSearch } from "./api";

export function AISearchBar({ smart }: { smart: ReturnType<typeof useSmartSearch> }) {
  const [open, setOpen] = useState(false);
  const tooLong = Array.from(smart.question.trim()).length > 500;
  return (
    <div className="smart-search">
      <button
        type="button"
        aria-expanded={open}
        aria-controls="smart-form"
        onClick={() => setOpen(!open)}
      >
        <Sparkles aria-hidden="true" />
        חיפוש חכם
        <ChevronDown aria-hidden="true" className={open ? "rotate-180" : ""} />
      </button>
      <span role="status" className={smart.provider ? "chip" : undefined}>
        {smart.provider && (smart.provider === "openai" ? "פענוח באמצעות OpenAI" : "פענוח מקומי")}
      </span>
      <form
        id="smart-form"
        hidden={!open}
        aria-busy={smart.pending}
        onSubmit={(event) => {
          event.preventDefault();
          if (!tooLong) smart.submit();
        }}
      >
        <div className="flex flex-wrap items-end gap-3">
          <label className="flex-1 basis-80">
            שאלה בשפה חופשית
            <input
              type="text"
              autoComplete="off"
              value={smart.question}
              placeholder="הצג בקשות שאושרו לעמותות בספורט ב-2025"
              aria-describedby="smart-hint smart-feedback"
              aria-invalid={tooLong || !!smart.error}
              onChange={(event) => smart.edit(event.target.value)}
            />
          </label>
          <button className="primary" disabled={tooLong || !smart.question.trim() || smart.pending}>
            <Search aria-hidden="true" />
            חיפוש לפי שאלה
          </button>
        </div>
        <p id="smart-hint">אם הוגדר שירות OpenAI, השאלה תישלח אליו. אין להזין מידע אישי או רגיש.</p>
        <div id="smart-feedback">
          {tooLong ? (
            <p role="alert">יש לקצר את השאלה ל־500 תווים לכל היותר.</p>
          ) : smart.error ? (
            <p role="alert">
              {smart.error instanceof ApiError && smart.error.status === 422
                ? smart.error.message
                : "לא ניתן לפענח את השאלה כרגע. נסו שוב או השתמשו במסננים."}{" "}
              התוצאות לא השתנו.
            </p>
          ) : (
            <p role="status">{smart.pending ? "מפענחים את השאלה…" : smart.warning}</p>
          )}
        </div>
      </form>
    </div>
  );
}
