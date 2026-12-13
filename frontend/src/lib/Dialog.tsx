import { useLayoutEffect, useRef, type ReactNode } from "react";
import { X } from "lucide-react";

type Props = {
  title: string;
  children: ReactNode;
  close: () => void;
  busy?: boolean;
  panel?: boolean;
};
export function Dialog({ title, children, close, busy, panel }: Props) {
  const ref = useRef<HTMLDialogElement>(null);
  useLayoutEffect(() => {
    const dialog = ref.current!;
    dialog.showModal();
    dialog.querySelector<HTMLElement>("[data-initial-focus]")?.focus();
    return () => dialog.close();
  }, []);
  return (
    <dialog
      ref={ref}
      aria-label={title}
      className={panel ? "drawer" : "modal"}
      onCancel={(e) => {
        e.preventDefault();
        e.stopPropagation();
        if (!busy) close();
      }}
      onClick={(e) => {
        if (panel && !busy && e.target === e.currentTarget) close();
      }}
    >
      <div className="dialog-body">
        <div className="flex items-center justify-between gap-3">
          <h2>{title}</h2>
          <button className="icon" aria-label="סגירה" disabled={busy} onClick={close}>
            <X />
          </button>
        </div>
        {children}
      </div>
    </dialog>
  );
}
