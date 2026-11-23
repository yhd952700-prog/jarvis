// Thin API client for the three A3 faces. Credentials are never held
// in page state beyond a form submit, and responses are rendered
// without ever echoing secret material back (the backends guarantee
// this too; the UI additionally never asks for it).

export class ApiError extends Error {
  status: number;
  code: string;
  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

import { authHeaders } from "./auth";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = authHeaders(init?.headers);
  if (!headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  const res = await fetch(path, {
    ...init,
    headers,
  });
  if (!res.ok) {
    let code = "";
    let message = `请求没成功（${res.status}）`;
    try {
      const body = await res.json();
      const detail = (body && body.detail) || {};
      if (typeof detail === "object") {
        code = detail.code || "";
        if (detail.message) message = detail.message;
      } else if (typeof detail === "string") {
        message = detail;
      }
    } catch {
      /* keep the generic message */
    }
    throw new ApiError(res.status, code, message);
  }
  return (await res.json()) as T;
}

export const api = {
  get: <T>(path: string) => request<T>(path),
  post: <T>(path: string, body?: unknown) =>
    request<T>(path, {
      method: "POST",
      body: body === undefined ? undefined : JSON.stringify(body),
    }),
  put: <T>(path: string, body: unknown) =>
    request<T>(path, { method: "PUT", body: JSON.stringify(body) }),
};

/** Human wording for a failed OAuth start (e.g. service not set up yet). */
export function humanOAuthError(err: unknown): string {
  if (err instanceof ApiError) {
    if (err.status === 400) {
      return "这个服务还没完成接入设置，暂时连不上。请先在服务商那边完成应用登记，再回来试。";
    }
    if (err.status === 403) return "只有机主本人能发起连接。";
    return err.message;
  }
  return "连接没发起成功，请稍后再试。";
}
