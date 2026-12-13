import { ChevronRight, ChevronLeft } from "lucide-react";
import type { RequestPage } from "./types";
type Props = {
  data: RequestPage;
  changeSize: (size: number) => void;
  changePage: (page: number) => void;
};
export function TablePagination({ data, changeSize, changePage }: Props) {
  return (
    <nav
      aria-label="ניווט בתוצאות"
      className="pagination flex flex-wrap items-center justify-between gap-3"
    >
      <label className="flex items-center gap-2">
        תוצאות בעמוד
        <select value={data.page_size} onChange={(e) => changeSize(Number(e.target.value))}>
          {[20, 50, 100].map((size) => (
            <option key={size}>{size}</option>
          ))}
        </select>
      </label>
      <div className="flex items-center gap-3">
        <button
          className="icon"
          aria-label="העמוד הקודם"
          disabled={data.page <= 1}
          onClick={() => changePage(data.page - 1)}
        >
          <ChevronRight />
        </button>
        <span>
          עמוד {data.page} מתוך {data.total_pages}
        </span>
        <button
          className="icon"
          aria-label="העמוד הבא"
          disabled={data.page >= data.total_pages}
          onClick={() => changePage(data.page + 1)}
        >
          <ChevronLeft />
        </button>
      </div>
    </nav>
  );
}
