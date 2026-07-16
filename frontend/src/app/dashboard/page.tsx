"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { noticeApi } from "@/lib/api";
import type { NoticeItem } from "@/lib/types";

const STATUS_MAP: Record<string, { label: string; cls: string }> = {
  draft: { label: "草稿", cls: "" },
  pending_review: { label: "待審批", cls: "warning" },
  pending_principal: { label: "待校長審批", cls: "warning" },
  approved: { label: "已通過", cls: "good" },
  rejected: { label: "已駁回", cls: "danger" },
  sent: { label: "已發送", cls: "good" },
};

export default function DashboardPage() {
  const [notices, setNotices] = useState<NoticeItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    noticeApi.list().then((res) => setNotices(res.items)).catch(() => {}).finally(() => setLoading(false));
  }, []);

  const pending = notices.filter((n) => n.status === "pending_review" || n.status === "pending_principal").length;
  const drafts = notices.filter((n) => n.status === "draft").length;
  const approved = notices.filter((n) => n.status === "approved").length;

  return (
    <>
      {/* Topbar */}
      <section style={{ display: "flex", justifyContent: "space-between", gap: 12, alignItems: "center" }}>
        <div>
          <p style={{ margin: "0 0 4px", color: "#a55b2a", fontSize: 13, fontWeight: 700 }}>WENDY / 工作台</p>
          <h2 style={{ margin: 0, fontSize: 22 }}>早上好，Wendy 👋</h2>
          <p style={{ margin: "4px 0 0", color: "#667085" }}>
            {pending > 0 ? `你有 ${pending} 份通告待審批` : "今天暫無待審批通告"}
          </p>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <Link href="/dashboard/wendy/notices/new">
            <button className="button primary">＋ 新建通告</button>
          </Link>
        </div>
      </section>

      {/* Stats Grid */}
      <section className="stats-grid" style={{ display: "grid", gridTemplateColumns: "repeat(4, minmax(120px, 1fr))", gap: 10 }}>
        {[
          { label: "待審批", value: pending, color: "#936a00" },
          { label: "草稿", value: drafts, color: "#667085" },
          { label: "已通過", value: approved, color: "#027a48" },
          { label: "通告總數", value: loading ? "—" : notices.length, color: "#155eef" },
        ].map((s) => (
          <div key={s.label} className="stat" style={{ background: "#fff", border: "1px solid #d8dee6", borderRadius: 8, padding: "10px 12px", boxShadow: "0 10px 30px rgba(16,24,40,0.08)" }}>
            <span style={{ display: "block", color: "#667085", fontSize: 13 }}>{s.label}</span>
            <strong style={{ display: "block", marginTop: 4, fontSize: 22, color: s.color }}>{s.value}</strong>
          </div>
        ))}
      </section>

      {/* 快捷入口 */}
      <section className="stats-grid" style={{ display: "grid", gridTemplateColumns: "repeat(3, minmax(120px, 1fr))", gap: 10 }}>
        {[
          { href: "/dashboard/wendy/notices/new", icon: "📝", label: "新建通告", desc: "AI 輔助生成" },
          { href: "/dashboard/wendy/substitute", icon: "🔄", label: "代課安排", desc: "智能匹配 Top 3" },
          { href: "/dashboard/wendy/calendar", icon: "📅", label: "月曆", desc: "公假及代課統計" },
        ].map((s) => (
          <Link key={s.href} href={s.href} style={{ textDecoration: "none" }}>
            <div className="stat" style={{ textAlign: "center", background: "#fff", border: "1px solid #d8dee6", borderRadius: 8, padding: "14px 12px", boxShadow: "0 10px 30px rgba(16,24,40,0.08)", cursor: "pointer" }}>
              <span style={{ fontSize: 24 }}>{s.icon}</span>
              <strong style={{ display: "block", marginTop: 6, fontSize: 14, color: "#1d2939" }}>{s.label}</strong>
              <span style={{ display: "block", color: "#667085", fontSize: 12, marginTop: 2 }}>{s.desc}</span>
            </div>
          </Link>
        ))}
      </section>

      {/* 最近通告面板 */}
      <section className="panel" style={{ background: "#fff", border: "1px solid #d8dee6", borderRadius: 8, boxShadow: "0 10px 30px rgba(16,24,40,0.08)", padding: 12 }}>
        <div className="panel-header" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10, marginBottom: 10 }}>
          <h3 style={{ margin: 0, fontSize: 16 }}>最近通告</h3>
          <Link href="/dashboard/wendy/notices">
            <button className="button small" style={{ border: "1px solid #d8dee6", background: "#fff", borderRadius: 8, padding: "6px 8px", fontSize: 12, fontWeight: 700, cursor: "pointer" }}>查看全部 →</button>
          </Link>
        </div>
        <div className="table-wrap">
          <table style={{ width: "100%", borderCollapse: "collapse" }}>
            <thead>
              <tr>
                <th style={{ padding: "8px 8px", textAlign: "left", borderBottom: "1px solid #d8dee6", color: "#344054", background: "#f8fafc", fontSize: 12 }}>標題</th>
                <th style={{ padding: "8px 8px", textAlign: "left", borderBottom: "1px solid #d8dee6", color: "#344054", background: "#f8fafc", fontSize: 12 }}>狀態</th>
                <th style={{ padding: "8px 8px", textAlign: "left", borderBottom: "1px solid #d8dee6", color: "#344054", background: "#f8fafc", fontSize: 12 }}>創建時間</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={3} style={{ padding: 20, textAlign: "center", color: "#667085" }}>載入中...</td></tr>
              ) : notices.length === 0 ? (
                <tr><td colSpan={3} style={{ padding: 20, textAlign: "center", color: "#667085" }}>暫無通告</td></tr>
              ) : (
                notices.slice(0, 5).map((n) => {
                  const cfg = STATUS_MAP[n.status] || STATUS_MAP.draft;
                  return (
                    <tr key={n.id}>
                      <td style={{ padding: "8px 8px", borderBottom: "1px solid #d8dee6", fontSize: 13 }}>
                        <Link href={`/dashboard/wendy/notices/${n.id}`} style={{ color: "#1d2939", textDecoration: "none", fontWeight: 700 }}>{n.title}</Link>
                      </td>
                      <td style={{ padding: "8px 8px", borderBottom: "1px solid #d8dee6", fontSize: 13 }}>
                        <span className={`pill ${cfg.cls}`} style={{ display: "inline-flex", alignItems: "center", borderRadius: 999, padding: "3px 7px", fontSize: 11, fontWeight: 700, whiteSpace: "nowrap",
                          ...(cfg.cls === "warning" ? { background: "#fffaeb", color: "#936a00" } : {}),
                          ...(cfg.cls === "good" ? { background: "#ecfdf3", color: "#027a48" } : {}),
                          ...(cfg.cls === "danger" ? { background: "#fef3f2", color: "#b42318" } : {}),
                          ...(!cfg.cls ? { background: "#eef4ff", color: "#1849a9" } : {}),
                        }}>{cfg.label}</span>
                      </td>
                      <td style={{ padding: "8px 8px", borderBottom: "1px solid #d8dee6", fontSize: 13, color: "#667085" }}>{n.created_at?.slice(0, 10)}</td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
