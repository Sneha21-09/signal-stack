export class ApiError extends Error {
  constructor(message: string, public status: number, public details?: { field: string; message: string }[]) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api${path}`, { ...init, headers: init?.body instanceof FormData ? undefined : { "Content-Type": "application/json", ...init?.headers } });
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    let details;
    try {
      const j = await res.json();
      msg = j.error?.message ?? msg;
      details = j.error?.details;
    } catch {}
    throw new ApiError(msg, res.status, details);
  }
  if (res.status === 204) return undefined as T;
  const type = res.headers.get("content-type") ?? "";
  return (type.includes("json") ? res.json() : res.text()) as Promise<T>;
}

export const api = {
  get: <T,>(p: string) => request<T>(p),
  post: <T,>(p: string, body?: unknown) => request<T>(p, { method: "POST", body: body === undefined ? undefined : JSON.stringify(body) }),
  patch: <T,>(p: string, body: unknown) => request<T>(p, { method: "PATCH", body: JSON.stringify(body) }),
  del: (p: string) => request<void>(p, { method: "DELETE" }),
  upload: <T,>(p: string, file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return request<T>(p, { method: "POST", body: fd });
  },
};
