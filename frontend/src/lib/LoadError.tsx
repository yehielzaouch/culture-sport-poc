export function LoadError({ retry, subject }: { retry: () => void; subject: string }) {
  return (
    <div className="feedback" role="alert">
      לא ניתן לטעון את {subject} כרגע.
      <button className="outline-btn" onClick={retry}>
        ניסיון חוזר
      </button>
    </div>
  );
}
