/* API 调用封装 — 适配新统一响应格式 */

import type {
  ApiResponse, NoticeTemplate,
  GenerateRequest, GenerateResponse,
  NoticeItem, TeacherItem,
  MatchResult,
} from "./types";

const API_BASE = "http://localhost:8000/api/v1";

async function request<T>(url: string, options?: RequestInit): Promise<ApiResponse<T>> {
  const res = await fetch(`${API_BASE}${url}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    const msg = typeof err.detail === "string" ? err.detail : err.message || `请求失败 (${res.status})`;
    throw new Error(msg);
  }
  return res.json();
}

/** 从 ApiResponse 中提取 data */
function dataOf<T>(resp: ApiResponse<T>): T {
  return resp.data;
}

// ─── 范本 API ─────────────────────

export const templateApi = {
  list: async (category?: string) => {
    const resp = await request<NoticeTemplate[]>(`/wendy/templates${category ? `?category=${encodeURIComponent(category)}` : ""}`);
    return { items: dataOf(resp), total: resp.total || 0 };
  },

  get: async (id: number) => {
    const resp = await request<NoticeTemplate>(`/wendy/templates/${id}`);
    return dataOf(resp);
  },

  create: (data: { title: string; category: string; content: string; variables: any[] }) =>
    request<NoticeTemplate>("/wendy/templates", {
      method: "POST",
      body: JSON.stringify(data),
    }).then(dataOf),

  update: (id: number, data: any) =>
    request<NoticeTemplate>(`/wendy/templates/${id}`, {
      method: "PUT",
      body: JSON.stringify(data),
    }).then(dataOf),

  delete: (id: number) =>
    request<any>(`/wendy/templates/${id}`, { method: "DELETE" }).then(dataOf),
};

// ─── 通告生成 API ────────────────

export const generateApi = {
  generate: (data: GenerateRequest) =>
    request<GenerateResponse>("/wendy/notices/generate", {
      method: "POST",
      body: JSON.stringify(data),
    }).then(dataOf),
};

// ─── 通告 API ────────────────────

export const noticeApi = {
  list: async (status?: string, page = 1) => {
    const params = new URLSearchParams({ page: String(page), page_size: "20" });
    if (status) params.set("status", status);
    const resp = await request<NoticeItem[]>(`/wendy/notices?${params}`);
    return { items: dataOf(resp) || [], total: resp.total || 0, page: resp.page || 1, page_size: resp.page_size || 20 };
  },

  get: async (id: number) => {
    const resp = await request<NoticeItem>(`/wendy/notices/${id}`);
    return dataOf(resp);
  },

  create: (data: { title: string; content_zh: string; template_id?: number; category?: string; target_grade?: string }) =>
    request<NoticeItem>("/wendy/notices", {
      method: "POST",
      body: JSON.stringify(data),
    }).then(dataOf),

  update: (id: number, data: Partial<NoticeItem>) =>
    request<NoticeItem>(`/wendy/notices/${id}`, {
      method: "PUT",
      body: JSON.stringify(data),
    }).then(dataOf),

  submit: (id: number) =>
    request<NoticeItem>(`/wendy/notices/${id}/submit`, { method: "POST" }).then(dataOf),

  send: (id: number) =>
    request<NoticeItem>(`/wendy/notices/${id}/send`, { method: "POST" }).then(dataOf),

  generateEnglish: (id: number) =>
    request<NoticeItem>(`/wendy/notices/${id}/generate-english`, { method: "POST" }).then(dataOf),

  batchSend: (ids: number[]) =>
    request<any>("/wendy/notices/batch-send", { method: "POST", body: JSON.stringify({ ids }) }).then(dataOf),

  approve: (id: number, action: "approve" | "reject", role: string = "reviewer", comment?: string) =>
    request<NoticeItem>(`/wendy/notices/${id}/approve`, {
      method: "POST",
      body: JSON.stringify({ action, role, comment: comment || "", approver: role === "principal" ? "校長" : "上级" }),
    }).then(dataOf),
};

// ─── 代课 API ────────────────────

export const teacherApi = {
  list: async () => {
    const resp = await request<TeacherItem[]>("/wendy/teachers");
    return { items: dataOf(resp) || [], total: resp.total || 0 };
  },
  create: (data: { name: string; subjects: string[]; periods_per_week: number }) =>
    request<TeacherItem>("/wendy/teachers", { method: "POST", body: JSON.stringify(data) }).then(dataOf),
};

export const timetableApi = {
  batch: (entries: { teacher_id: number; day_of_week: number; period: number; class_name: string; subject: string }[]) =>
    request<any>("/wendy/timetable/batch", { method: "POST", body: JSON.stringify(entries) }).then(dataOf),
};

export const leaveApi = {
  list: async (date?: string) => {
    const url = date ? `/wendy/leaves?date=${date}` : "/wendy/leaves";
    const resp = await request<any[]>(url);
    return { items: dataOf(resp) || [], total: resp.total || 0 };
  },
  create: (data: { teacher_id: number; start_date: string; end_date: string; reason?: string }) =>
    request<any>("/wendy/leaves", { method: "POST", body: JSON.stringify(data) }).then(dataOf),
};

export const substituteApi = {
  match: (date: string) =>
    request<MatchResult[]>("/wendy/substitute/match", {
      method: "POST", body: JSON.stringify({ date }),
    }).then(dataOf),

  arrangements: async (date?: string) => {
    const url = date ? `/wendy/substitute/arrangements?date=${date}` : "/wendy/substitute/arrangements";
    const resp = await request<any[]>(url);
    return { items: dataOf(resp) || [], total: resp.total || 0 };
  },

  assign: (id: number, teacher_id: number, confirmed_by?: string) =>
    request<any>(`/wendy/substitute/arrangements/${id}/assign`, {
      method: "POST",
      body: JSON.stringify({ substitute_teacher_id: teacher_id, confirmed_by: confirmed_by || "Wendy" }),
    }).then(dataOf),

  cancel: (id: number) =>
    request<any>(`/wendy/substitute/arrangements/${id}/cancel`, { method: "POST" }).then(dataOf),

  today: () =>
    request<any>("/wendy/substitute/today").then(dataOf),
};

// ─── 月历 API ────────────────────

export const calendarApi = {
  get: (year: number, month: number) =>
    request<any>(`/wendy/calendar/${year}/${month}`).then(dataOf),

  weeklySummary: () =>
    request<any>("/wendy/calendar/weekly-summary").then(dataOf),
};
