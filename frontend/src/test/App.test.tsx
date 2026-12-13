import { describe, it, expect, vi } from "vitest";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { QueryClientProvider } from "@tanstack/react-query";
import App from "../App";
import supportLogo from "../assets/support-logo.svg";
import { createQueryClient } from "../lib/queryClient";
import { amount, submissionDate } from "../lib/formatters";
import type { SavedQuery } from "../features/saved-queries/api";

const filters = {
  organization_type: "nonprofit",
  support_domain: "sport",
  status: "approved",
  support_year: 2025,
} as const;
const options = {
  organization_types: ["nonprofit"],
  support_domains: ["sport", "libraries"],
  statuses: ["approved", "rejected"],
  support_years: [2025, 2024, 2023],
};
const row = {
  ...filters,
  id: 205,
  request_number: "SUP-2025-005",
  organization_name: "עמותת ספורט לנוער עמק תמר",
  requested_amount: "824500.00",
  approved_amount: "824500.00",
  submitted_at: "2025-09-25",
};
const saved: SavedQuery = {
  id: "00000000-0000-4000-8000-000000000001",
  name: "בקשות ספורט שאושרו",
  filters,
  created_at: "2025-09-25T00:00:00Z",
};
const button = (name: string | RegExp) => screen.getByRole("button", { name }) as HTMLButtonElement;
const click = (name: string | RegExp) => fireEvent.click(button(name));
function change(label: string, value: string) {
  fireEvent.change(screen.getByRole("combobox", { name: label }), { target: { value } });
}
function manual() {
  change("סוג הגוף המגיש", "nonprofit");
  change("תחום התמיכה", "sport");
  change("סטטוס הבקשה", "approved");
  change("שנת התמיכה", "2025");
}
function mount(
  initial: SavedQuery[] = [],
  intercept?: (url: URL, method: string) => Response | Promise<Response> | undefined,
) {
  let list = initial;
  const searches: URLSearchParams[] = [];
  const writes: { path: string; method: string; body: unknown }[] = [];
  const fetcher = vi.fn(async (path: string, init: RequestInit = {}) => {
    const url = new URL(path, "http://localhost");
    const method = init.method ?? "GET";
    const override = intercept?.(url, method);
    if (override) return override;
    if (method !== "GET")
      writes.push({ path, method, body: init.body ? JSON.parse(String(init.body)) : null });
    if (path === "/api/v1/filter-options") return Response.json(options);
    if (path === "/api/v1/saved-queries" && method === "POST") {
      const entry = { ...saved, ...JSON.parse(String(init.body)) };
      list = [entry, ...list];
      return Response.json(entry, { status: 201 });
    }
    if (path === "/api/v1/saved-queries") return Response.json(list);
    if (method === "DELETE") {
      list = list.filter((item) => !path.endsWith(item.id));
      return new Response(null, { status: 204 });
    }
    if (url.pathname !== "/api/v1/support-requests") throw Error(path);
    const query = url.searchParams;
    searches.push(query);
    const page = Number(query.get("page")),
      page_size = Number(query.get("page_size"));
    const total = query.get("support_domain") === "libraries" ? 0 : query.has("status") ? 8 : 300;
    // Return a representative seed row. Totals and page boundaries come from the API.
    return Response.json({
      items: total ? [row] : [],
      total,
      page,
      page_size,
      total_pages: Math.ceil(total / page_size),
    });
  });
  vi.stubGlobal("fetch", fetcher);
  render(
    <QueryClientProvider client={createQueryClient()}>
      <App />
    </QueryClientProvider>,
  );
  return { fetcher, searches, writes };
}

describe("Manual search", () => {
  it("applies only submitted criteria, shows an empty result and resets", async () => {
    const { fetcher, searches } = mount();
    await screen.findByText("300 תוצאות");
    const logo = within(screen.getByRole("banner")).getByAltText("");
    expect(logo.getAttribute("src")).toBe(supportLogo);
    expect(screen.getByRole("heading", { level: 1, name: "חיפוש בקשות תמיכה" })).toBeTruthy();
    expect(fetcher).toHaveBeenCalledTimes(3);
    expect(button("העמוד הקודם").disabled).toBe(true);
    manual();
    expect(searches).toHaveLength(1);
    expect(button("שמירת חיפוש").disabled).toBe(true);
    click("חיפוש");
    await screen.findByText("8 תוצאות");
    expect(Object.fromEntries(searches.at(-1)!)).toEqual({
      ...filters,
      support_year: "2025",
      page: "1",
      page_size: "20",
      sort_by: "submitted_at",
      sort_order: "desc",
    });
    expect(button("העמוד הבא").disabled).toBe(true);
    expect(screen.getByText(row.request_number).dir).toBe("ltr");
    change("תחום התמיכה", "libraries");
    change("סטטוס הבקשה", "rejected");
    click("חיפוש");
    await screen.findByText(/לא נמצאו/);
    expect(screen.queryByRole("table")).toBeNull();
    click("איפוס מסננים");
    await screen.findByText("300 תוצאות");
    expect(
      screen
        .getAllByRole("combobox")
        .slice(0, 4)
        .every((el) => (el as HTMLSelectElement).value === ""),
    ).toBe(true);
  });
  it.each([
    ["מס׳ בקשה", "request_number"],
    ["שנת תמיכה", "support_year"],
    ["סכום מבוקש", "requested_amount"],
    ["תאריך הגשה", "submitted_at"],
  ])("sorts %s and returns to page one", async (label, field) => {
    const { searches } = mount();
    await screen.findByText("300 תוצאות");
    click("העמוד הבא");
    await screen.findByText("עמוד 2 מתוך 15");
    expect(document.activeElement).toBe(screen.getByText("300 תוצאות"));
    for (const direction of ["ascending", "descending"]) {
      click(label);
      await waitFor(() =>
        expect(button(label).closest("th")?.getAttribute("aria-sort")).toBe(direction),
      );
      expect(screen.getByText("עמוד 1 מתוך 15")).toBeTruthy();
    }
    expect(searches.some((q) => q.get("sort_by") === field && q.get("sort_order") === "asc")).toBe(
      true,
    );
  });
  it("retains criteria when paging and changing size", async () => {
    const { searches } = mount();
    await screen.findByText("300 תוצאות");
    change("שנת התמיכה", "2025");
    click("חיפוש");
    await screen.findByRole("table");
    click("העמוד הבא");
    await screen.findByText("עמוד 2 מתוך 15");
    change("תוצאות בעמוד", "50");
    await screen.findByText("עמוד 1 מתוך 6");
    change("תוצאות בעמוד", "100");
    await screen.findByText("עמוד 1 מתוך 3");
    expect(searches.at(-1)?.get("support_year")).toBe("2025");
  });
  it("ignores a late search after reset", async () => {
    let resolve!: (r: Response) => void;
    const late = new Promise<Response>((r) => {
      resolve = r;
    });
    mount([], (url) => (url.searchParams.has("status") ? late : undefined));
    await screen.findByText("300 תוצאות");
    manual();
    click("חיפוש");
    await screen.findByText("טוען בקשות…");
    click("איפוס");
    resolve(Response.json({ items: [], total: 0, page: 1, page_size: 20, total_pages: 0 }));
    await screen.findByText("300 תוצאות");
    expect(screen.queryByText(/לא נמצאו/)).toBeNull();
  });
  it("distinguishes zero from missing amounts and keeps ISO dates", () => {
    expect(amount(null)).toBe("—");
    expect(amount("0.00")).toContain("0");
    expect(amount("824500.25")).toContain("824,500.25");
    expect(submissionDate("2024-12-22")).toMatch(/22.12.2024/);
  });
});

describe("Smart search", () => {
  const question = "הצג בקשות שאושרו לעמותות בספורט ב-2025";
  const path = "/api/v1/ai/parse";
  const input = () => screen.getByRole("textbox", { name: "שאלה בשפה חופשית" }) as HTMLInputElement;
  function edit(value = question) {
    fireEvent.change(input(), { target: { value } });
  }
  const ok = () => Response.json({ filters, provider: "keyword", warnings: ["שירות לא זמין"] });

  it("keeps pasted restrictions beyond 500 characters and sends nothing", async () => {
    const { fetcher } = mount();
    await screen.findByText("300 תוצאות");
    click("חיפוש חכם");
    const long = question.padEnd(500) + " בירושלים";
    edit(long);
    expect(input().maxLength).toBe(-1);
    expect(input().value).toBe(long);
    expect(button("חיפוש לפי שאלה").disabled).toBe(true);
    fireEvent.submit(input().form!);
    expect(screen.getByRole("alert").textContent).toContain("500");
    expect(fetcher).toHaveBeenCalledTimes(3);
  });

  it("retries the failed results GET without repeating interpretation", async () => {
    let failed = true;
    const { fetcher } = mount([], (url) => {
      if (url.pathname === path) return ok();
      if (failed && url.searchParams.has("status")) return new Response(null, { status: 503 });
    });
    await screen.findByText("300 תוצאות");
    click("חיפוש חכם");
    edit();
    click("חיפוש לפי שאלה");
    await screen.findByRole("alert");
    failed = false;
    click("ניסיון חוזר");
    await screen.findByText("8 תוצאות");
    expect(fetcher.mock.calls.filter(([url]) => url === path)).toHaveLength(1);
  });

  it("submits the sibling form, fills controls and saves only criteria", async () => {
    const { searches, writes, fetcher } = mount([], (url) =>
      url.pathname === path ? ok() : undefined,
    );
    await screen.findByText("300 תוצאות");
    expect(button("חיפוש חכם").getAttribute("aria-expanded")).toBe("false");
    click("העמוד הבא");
    await waitFor(() => expect(button("העמוד הקודם").disabled).toBe(false));
    click("חיפוש חכם");
    expect(button("חיפוש לפי שאלה").disabled).toBe(true);
    edit();
    fireEvent.submit(input().form!);
    await screen.findByText("8 תוצאות");
    expect(searches.at(-1)?.get("page")).toBe("1");
    expect(input().value).toBe(question);
    expect(screen.getByText("פענוח מקומי")).toBeTruthy();
    expect(screen.getByText("שירות לא זמין")).toBeTruthy();
    expect(screen.getAllByRole("combobox").map((x) => (x as HTMLSelectElement).value)).toEqual([
      "nonprofit",
      "sport",
      "approved",
      "2025",
      "20",
    ]);
    click("שמירת חיפוש");
    fireEvent.change(within(screen.getByRole("dialog")).getByRole("textbox"), {
      target: { value: saved.name },
    });
    click("שמירה");
    await screen.findByText("החיפוש נשמר בהצלחה");
    expect(writes[0].body).toEqual({ name: saved.name, filters });
    change("שנת התמיכה", "2024");
    click("חיפוש");
    await waitFor(() => expect(searches.at(-1)?.get("support_year")).toBe("2024"));
    click(/חיפושים שמורים/);
    fireEvent.click(await screen.findByText(saved.name));
    await waitFor(() => expect(searches.at(-1)?.get("support_year")).toBe("2025"));
    const calls = fetcher.mock.calls.filter(([url]) => url === path);
    expect(calls).toHaveLength(1);
    expect(JSON.parse(String(calls[0][1]?.body))).toEqual({ question });
  });

  it("preserves draft and results on failure then replaces all filters on correction", async () => {
    let retry = false;
    const { searches } = mount([], (url) =>
      url.pathname !== path
        ? undefined
        : retry
          ? Response.json({
              filters: { support_domain: "sport" },
              provider: "openai",
              warnings: [],
            })
          : Response.json({ detail: "בחרו תחום אחד בלבד" }, { status: 422 }),
    );
    await screen.findByText("300 תוצאות");
    manual();
    click("חיפוש");
    await screen.findByText("8 תוצאות");
    change("שנת התמיכה", "2024");
    click("חיפוש חכם");
    edit("ספורט או תרבות");
    click("חיפוש לפי שאלה");
    await screen.findByText(/בחרו תחום אחד בלבד/);
    expect(input().value).toBe("ספורט או תרבות");
    expect(screen.getByText("8 תוצאות")).toBeTruthy();
    expect(screen.getByDisplayValue("2024")).toBeTruthy();
    expect(searches).toHaveLength(2);
    retry = true;
    edit("בספורט");
    click("חיפוש לפי שאלה");
    await screen.findByText("300 תוצאות");
    expect(searches.at(-1)?.has("status")).toBe(false);
    expect(searches.at(-1)?.get("support_domain")).toBe("sport");
    expect(input().value).toBe("בספורט");
    expect(screen.getByText("פענוח באמצעות OpenAI")).toBeTruthy();
    edit("בספורט ב-2024");
    expect(screen.queryByText("פענוח באמצעות OpenAI")).toBeNull();
    click("חיפוש חכם");
    expect(screen.queryByRole("textbox")).toBeNull();
  });

  it("cancels obsolete interpretation on reset and blocks repeat submits", async () => {
    let resolve!: (r: Response) => void;
    const pending = new Promise<Response>((done) => {
      resolve = done;
    });
    const { fetcher, searches } = mount([], (url) => (url.pathname === path ? pending : undefined));
    await screen.findByText("300 תוצאות");
    click("חיפוש חכם");
    edit();
    click("חיפוש לפי שאלה");
    await screen.findByText("מפענחים את השאלה…");
    fireEvent.submit(input().form!);
    expect(button("שמירת חיפוש").disabled).toBe(true);
    click("איפוס");
    const calls = fetcher.mock.calls.filter(([url]) => url === path);
    expect(calls).toHaveLength(1);
    expect(calls[0][1]?.signal?.aborted).toBe(true);
    resolve(ok());
    await waitFor(() => expect(input().value).toBe(""));
    expect(searches).toHaveLength(1);
  });
});

describe("Shared searches", () => {
  it("refreshes after a save even when the initial list is pending", async () => {
    let first = true;
    let finish!: (response: Response) => void;
    const pending = new Promise<Response>((resolve) => {
      finish = resolve;
    });
    const { fetcher } = mount([], (url, method) => {
      if (first && url.pathname.endsWith("saved-queries") && method === "GET") {
        first = false;
        return pending;
      }
    });
    await screen.findByText("300 תוצאות");
    click("שמירת חיפוש");
    fireEvent.change(screen.getByRole("textbox"), { target: { value: saved.name } });
    click("שמירה");
    await screen.findByText("החיפוש נשמר בהצלחה");
    expect(
      fetcher.mock.calls.find(([url]) => url.endsWith("saved-queries"))?.[1]?.signal?.aborted,
    ).toBe(true);
    finish(Response.json([]));
    click(/חיפושים שמורים/);
    await screen.findByText(saved.name);
  });

  it("shows the applied saved year even outside the options list", async () => {
    const { searches } = mount([{ ...saved, filters: { support_year: 2030 } }]);
    await screen.findByText("300 תוצאות");
    click(/חיפושים שמורים/);
    fireEvent.click(await screen.findByText(saved.name));
    await screen.findByDisplayValue("2030");
    expect(searches.at(-1)?.get("support_year")).toBe("2030");
  });
  it("validates names, cancels without writing and saves only applied criteria", async () => {
    const { writes } = mount();
    await screen.findByText("300 תוצאות");
    click("שמירת חיפוש");
    click("ביטול");
    expect(writes).toHaveLength(0);
    manual();
    click("חיפוש");
    await screen.findByText("8 תוצאות");
    click("שמירת חיפוש");
    const input = screen.getByRole("textbox");
    expect(document.activeElement).toBe(input);
    for (const value of ["", "   ", "א".repeat(101)]) {
      fireEvent.change(input, { target: { value } });
      click("שמירה");
      expect(screen.getByRole("alert")).toBeTruthy();
      expect(writes).toHaveLength(0);
    }
    const name = "א".repeat(100);
    fireEvent.change(input, { target: { value: " " + name + " " } });
    click("שמירה");
    await screen.findByText("החיפוש נשמר בהצלחה");
    expect(writes).toEqual([
      { method: "POST", path: "/api/v1/saved-queries", body: { name, filters } },
    ]);
    click(/חיפושים שמורים/);
    await screen.findByText(name);
  });
  it("forces a refresh on replay and deletes only the confirmed UUID", async () => {
    const { searches, writes } = mount([
      saved,
      { ...saved, id: saved.id.slice(0, -1) + "2", filters: {} },
    ]);
    await screen.findByText("300 תוצאות");
    for (let i = 0; i < 2; i++) {
      click(/חיפושים שמורים/);
      fireEvent.click(screen.getAllByText(saved.name)[0]);
      await screen.findByText("8 תוצאות");
    }
    expect(searches).toHaveLength(3);
    click(/חיפושים שמורים/);
    fireEvent.click(screen.getAllByRole("button", { name: /מחיקת בקשות/ })[0]);
    expect(document.activeElement).toBe(button("ביטול"));
    click("ביטול");
    expect(writes).toHaveLength(0);
    fireEvent.click(screen.getAllByRole("button", { name: /מחיקת בקשות/ })[0]);
    click("מחיקה");
    await screen.findByText("החיפוש נמחק בהצלחה");
    await waitFor(() => expect(screen.getAllByText(saved.name)).toHaveLength(1));
    expect(writes).toEqual([
      { path: "/api/v1/saved-queries/" + saved.id, method: "DELETE", body: null },
    ]);
    click("סגירה");
    expect(screen.getByText("8 תוצאות")).toBeTruthy();
  });
  it("recovers from an entry deleted elsewhere", async () => {
    mount([saved], (_, method) =>
      method === "DELETE" ? new Response(null, { status: 404 }) : undefined,
    );
    await screen.findByText("300 תוצאות");
    click(/חיפושים שמורים/);
    click(/מחיקת בקשות/);
    click("מחיקה");
    await screen.findByText(/כבר לא קיים/);
  });
  it("keeps a failed write editable", async () => {
    mount([], (_, method) => (method === "POST" ? new Response(null, { status: 503 }) : undefined));
    await screen.findByText("300 תוצאות");
    click("שמירת חיפוש");
    fireEvent.change(screen.getByRole("textbox"), { target: { value: saved.name } });
    click("שמירה");
    await screen.findByRole("alert");
    expect(screen.getByDisplayValue(saved.name)).toBeTruthy();
  });
  it("explains the empty panel", async () => {
    mount();
    await screen.findByText("300 תוצאות");
    click(/חיפושים שמורים/);
    expect(within(screen.getByRole("dialog")).getByText("טרם נשמרו חיפושים")).toBeTruthy();
  });
  it("keeps the selection on delete failure and allows retry", async () => {
    let failed = true;
    mount([saved], (_, method) =>
      failed && method === "DELETE" ? new Response(null, { status: 503 }) : undefined,
    );
    await screen.findByText("300 תוצאות");
    click(/חיפושים שמורים/);
    click(/מחיקת בקשות/);
    click("מחיקה");
    await screen.findByText(/לא ניתן למחוק/);
    failed = false;
    click("מחיקה");
    await screen.findByText("טרם נשמרו חיפושים");
  });
  it("sends a single unfiltered save while a write is pending", async () => {
    let resolve!: (r: Response) => void;
    const pending = new Promise<Response>((r) => {
      resolve = r;
    });
    const { fetcher } = mount([], (_, method) => (method === "POST" ? pending : undefined));
    await screen.findByText("300 תוצאות");
    click("שמירת חיפוש");
    fireEvent.change(screen.getByRole("textbox"), { target: { value: "כל הבקשות" } });
    click("שמירה");
    const saving = await screen.findByRole("button", { name: "שומר…" });
    fireEvent.click(saving);
    const posts = fetcher.mock.calls.filter(([, init]) => init?.method === "POST");
    expect(posts).toHaveLength(1);
    expect(JSON.parse(String(posts[0][1]?.body))).toEqual({ name: "כל הבקשות", filters: {} });
    resolve(Response.json({ ...saved, filters: {} }, { status: 201 }));
    await screen.findByText("החיפוש נשמר בהצלחה");
  });
});
it.each(["filter-options", "support-requests", "saved-queries"])(
  "retries only %s",
  async (path) => {
    let failed = true;
    const { fetcher } = mount([], (url) =>
      failed && url.pathname.endsWith(path) ? new Response(null, { status: 503 }) : undefined,
    );
    await screen.findByRole("alert");
    if (path !== "support-requests") await screen.findByRole("table");
    failed = false;
    click("ניסיון חוזר");
    await waitFor(() => expect(screen.queryByRole("alert")).toBeNull());
    expect(fetcher).toHaveBeenCalledTimes(4);
    await screen.findByRole("table");
  },
);
