export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch("/api/v1" + path, init);
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const detail = body?.detail;
    throw new ApiError(
      response.status,
      typeof detail === "string" && /[א-ת]/.test(detail) && response.status < 500
        ? detail
        : "לא ניתן לטעון את הנתונים כרגע.",
    );
  }
  if (response.status === 204) return undefined as T;
  return response.json();
}
