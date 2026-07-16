/* API 类型定义 — 适配新统一响应格式 */

// ─── 统一响应 ────────────────────────────────

export interface ApiResponse<T = any> {
  code: number;
  data: T;
  message?: string;
  total?: number;
  page?: number;
  page_size?: number;
}

// ─── 范本 ────────────────────────────────────

export interface VariableDefine {
  name: string;
  label: string;
  type: "date" | "text" | "textarea" | "select";
  options?: string[];
}

export interface NoticeTemplate {
  id: number;
  title: string;
  category: string;
  content: string;
  variables: VariableDefine[];
  language: string;
  version: number;
  is_active: number;
  usage_count: number;
  created_at: string | null;
  updated_at: string | null;
}

// ─── 通告 ────────────────────────────────────

export interface NoticeItem {
  id: number;
  template_id: number | null;
  title: string;
  content_zh: string;
  content_en: string | null;
  category: string;
  target_grade: string;
  status: NoticeStatus;
  current_version: number;
  approver_reviewer: string | null;
  approver_principal: string | null;
  approve_comment: string | null;
  approved_at: string | null;
  created_by: string;
  created_at: string | null;
  updated_at: string | null;
}

export type NoticeStatus = "draft" | "pending_review" | "pending_principal" | "approved" | "rejected" | "sent";

// ─── 生成 ────────────────────────────────────

export interface GenerateRequest {
  template_id: number;
  variables: Record<string, string>;
}

export interface GenerateResponse {
  content_zh: string;
  content_en: string | null;
  summary: string | null;
}

// ─── 状态配置 ────────────────────────────────

export const STATUS_CONFIG: Record<string, { label: string; color: string; bg: string }> = {
  draft: { label: "草稿", color: "#667085", bg: "#F6F7F9" },
  pending_review: { label: "待上级审批", color: "#936A00", bg: "#FFFAEB" },
  pending_principal: { label: "待校长审批", color: "#936A00", bg: "#FFFAEB" },
  approved: { label: "已通过", color: "#027A48", bg: "#ECFDF5" },
  rejected: { label: "已驳回", color: "#B42318", bg: "#FEF3F2" },
  sent: { label: "已发送", color: "#175CD3", bg: "#EFF8FF" },
};

// ─── 范本分类配置 ────────────────────────────

export const CATEGORY_CONFIG: Record<string, { label: string; icon: string; color: string }> = {
  "考试安排": { label: "考试安排", icon: "📝", color: "#175CD3" },
  "假期通知": { label: "假期通知", icon: "🏖️", color: "#027A48" },
  "家长会": { label: "家长会", icon: "👨‍👩‍👧", color: "#6941C6" },
  "缴费提醒": { label: "缴费提醒", icon: "💰", color: "#936A00" },
  "天气": { label: "天气", icon: "🌤️", color: "#0086B4" },
  "其他": { label: "其他", icon: "📄", color: "#667085" },
};

// ─── 代课类型 ────────────────────────────────

export interface TeacherItem {
  id: number;
  name: string;
  email?: string;
  subjects: string[];
  periods_per_week: number;
  is_active: number;
  priority: number;
  note?: string;
}

export interface MatchCandidate {
  teacher_id: number;
  teacher_name: string;
  score: number;
  details: Record<string, any>;
  reason: string;
}

export interface MatchResult {
  period: number;
  period_label: string;
  subject: string;
  class_name: string;
  absent_teacher: string;
  absent_teacher_id: number;
  candidates: MatchCandidate[];
}
