"use client";

import { Suspense } from "react";
import { useState, useEffect } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { noticeApi } from "@/lib/api";
import type { NoticeItem } from "@/lib/types";

const STATUS_MAP: Record<string, { label: string; cls: string }> = {
  draft: { label: "草稿", cls: "" },
  pending_review: { label: "待上級審批", cls: "warning" },
  pending_principal: { label: "待校長審批", cls: "warning" },
  approved: { label: "已通過", cls: "good" },
  rejected: { label: "已駁回", cls: "danger" },
  sent: { label: "已發送", cls: "good" },
};

function NoticeListContent() {
  const searchParams = useSearchParams();
  const [notices, setNotices] = useState<NoticeItem[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [status, setStatus] = useState(searchParams.get("status") || "");
  const [page, setPage] = useState(1);
  const [selectedIds, setSelectedIds] = useState<Set<number>>(new Set());

  const fetchNotices = async () => {
    setLoading(true);
    try { const r = await noticeApi.list(status || undefined, page); setNotices(r.items); setTotal(r.total); }
    catch {} finally { setLoading(false); }
  };

  useEffect(() => { fetchNotices(); }, [status, page]);
  useEffect(() => { setStatus(searchParams.get("status") || ""); }, [searchParams]);

  const toggleSelect = (id: number) => {
    const next = new Set(selectedIds);
    if (next.has(id)) next.delete(id); else next.add(id);
    setSelectedIds(next);
  };

  const toggleSelectAll = () => {
    if (selectedIds.size === notices.length) { setSelectedIds(new Set()); }
    else { setSelectedIds(new Set(notices.map(n => n.id))); }
  };

  const handleBatchSend = async () => {
    if (selectedIds.size === 0) return;
    if (!confirm(`確定發送 ${selectedIds.size} 份通告？`)) return;
    try {
      await noticeApi.batchSend(Array.from(selectedIds));
      setSelectedIds(new Set());
      fetchNotices();
    } catch (e) { alert(e instanceof Error ? e.message : "批量發送失敗"); }
  };

  const STATUS_FILTERS = [
    { label: "全部", value: "" },
    { label: "草稿", value: "draft" },
    { label: "待上級審批", value: "pending_review" },
    { label: "待校長審批", value: "pending_principal" },
    { label: "已通過", value: "approved" },
    { label: "已駁回", value: "rejected" },
  ];

  return (
    <>
      {/* Topbar */}
      <section style={{ display: "flex", justifyContent: "space-between", gap: 12, alignItems: "center" }}>
        <div>
          <p style={{ margin: "0 0 4px", color: "#a55b2a", fontSize: 13, fontWeight: 700 }}>WENDY / 家長通告</p>
          <h2 style={{ margin: 0, fontSize: 22 }}>通告管理</h2>
          <p style={{ margin: "4px 0 0", color: "#667085" }}>管理所有家長通告，共 {total} 條</p>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <Link href="/dashboard/wendy/notices/templates">
            <button className="button" style={{ border: "1px solid #d8dee6", background: "#fff", color: "#1d2939", borderRadius: 8, padding: "8px 11px", fontWeight: 700, cursor: "pointer" }}>范本管理</button>
          </Link>
          <Link href="/dashboard/wendy/notices/new">
            <button className="button primary" style={{ border: "1px solid #23675f", background: "#23675f", color: "#fff", borderRadius: 8, padding: "8px 11px", fontWeight: 700, cursor: "pointer" }}>＋ 新建通告</button>
          </Link>
        </div>
      </section>

      {/* 筛选 */}
      <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
        {STATUS_FILTERS.map((f) => (
          <button key={f.value} onClick={() => { setStatus(f.value); setPage(1); }}
            className="button small"
            style={{
              border: status === f.value ? "1px solid #23675f" : "1px solid #d8dee6",
              background: status === f.value ? "#23675f" : "#fff",
              color: status === f.value ? "#fff" : "#667085",
              borderRadius: 8, padding: "6px 8px", fontSize: 12, fontWeight: 700, cursor: "pointer",
            }}>
            {f.label}
          </button>
        ))}
      </div>

      {/* 通告表格 */}
      <section className="panel" style={{ background: "#fff", border: "1px solid #d8dee6", borderRadius: 8, boxShadow: "0 10px 30px rgba(16,24,40,0.08)", padding: 12 }}>
        <div className="toolbar-line" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10, marginBottom: 10 }}>
          <p style={{ margin: 0, color: "#667085", fontSize: 13 }}>{total} 份通告{notices.filter(n=>n.status==="pending_review"||n.status==="pending_principal").length > 0 ? `，${notices.filter(n=>n.status==="pending_review"||n.status==="pending_principal").length} 份等待審批` : ""}</p>
          <div style={{ display: "flex", gap: 8 }}>
            {selectedIds.size > 0 && (
              <button onClick={handleBatchSend} className="button small primary"
                style={{ border: "1px solid #027a48", background: "#027a48", color: "#fff", borderRadius: 8, padding: "6px 8px", fontSize: 12, fontWeight: 700, cursor: "pointer" }}>
                📤 批量發送 ({selectedIds.size})
              </button>
            )}
          </div>
        </div>
        <div className="table-wrap" style={{ overflowX: "auto" }}>
          <table style={{ width: "100%", borderCollapse: "collapse", minWidth: 600 }}>
            <thead>
              <tr>
                <th style={{ width: 36, padding: "8px 8px", textAlign: "center", borderBottom: "1px solid #d8dee6", color: "#344054", background: "#f8fafc", fontSize: 12 }}>
                  <input type="checkbox" checked={selectedIds.size === notices.length && notices.length > 0} onChange={toggleSelectAll} style={{ cursor: "pointer" }} />
                </th>
                <th style={{ width: "30%", padding: "8px 8px", textAlign: "left", borderBottom: "1px solid #d8dee6", color: "#344054", background: "#f8fafc", fontSize: 12 }}>標題</th>
                <th style={{ width: "15%", padding: "8px 8px", textAlign: "left", borderBottom: "1px solid #d8dee6", color: "#344054", background: "#f8fafc", fontSize: 12 }}>狀態</th>
                <th style={{ width: "12%", padding: "8px 8px", textAlign: "left", borderBottom: "1px solid #d8dee6", color: "#344054", background: "#f8fafc", fontSize: 12 }}>創建人</th>
                <th style={{ width: "18%", padding: "8px 8px", textAlign: "left", borderBottom: "1px solid #d8dee6", color: "#344054", background: "#f8fafc", fontSize: 12 }}>創建時間</th>
                <th style={{ width: "15%", padding: "8px 8px", textAlign: "right", borderBottom: "1px solid #d8dee6", color: "#344054", background: "#f8fafc", fontSize: 12 }}>操作</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={6} style={{ padding: 20, textAlign: "center", color: "#667085", fontSize: 13 }}>載入中...</td></tr>
              ) : notices.length === 0 ? (
                <tr><td colSpan={6} style={{ padding: 20, textAlign: "center", color: "#667085", fontSize: 13 }}>
                  暫無通告<br />
                  <Link href="/dashboard/wendy/notices/new" style={{ color: "#23675f", fontWeight: 700 }}>＋ 創建第一份通告</Link>
                </td></tr>
              ) : (
                notices.map((n) => {
                  const cfg = STATUS_MAP[n.status] || STATUS_MAP.draft;
                  return (
                    <tr key={n.id}>
                      <td style={{ padding: "8px 8px", borderBottom: "1px solid #d8dee6", fontSize: 13, textAlign: "center" }}>
                        <input type="checkbox" checked={selectedIds.has(n.id)} onChange={() => toggleSelect(n.id)} style={{ cursor: "pointer" }} />
                      </td>
                      <td style={{ padding: "8px 8px", borderBottom: "1px solid #d8dee6", fontSize: 13 }}>
                        <Link href={`/dashboard/wendy/notices/${n.id}`} style={{ color: "#1d2939", textDecoration: "none", fontWeight: 700 }}>{n.title}</Link>
                      </td>
                      <td style={{ padding: "8px 8px", borderBottom: "1px solid #d8dee6", fontSize: 13 }}>
                        <span className={`pill ${cfg.cls}`} style={{
                          display: "inline-flex", alignItems: "center", borderRadius: 999, padding: "3px 7px", fontSize: 11, fontWeight: 700, whiteSpace: "nowrap",
                          ...(cfg.cls === "warning" ? { background: "#fffaeb", color: "#936a00" } : {}),
                          ...(cfg.cls === "good" ? { background: "#ecfdf3", color: "#027a48" } : {}),
                          ...(cfg.cls === "danger" ? { background: "#fef3f2", color: "#b42318" } : {}),
                          ...(!cfg.cls ? { background: "#eef4ff", color: "#1849a9" } : {}),
                        }}>{cfg.label}</span>
                      </td>
                      <td style={{ padding: "8px 8px", borderBottom: "1px solid #d8dee6", fontSize: 13, color: "#667085" }}>{n.created_by}</td>
                      <td style={{ padding: "8px 8px", borderBottom: "1px solid #d8dee6", fontSize: 13, color: "#667085" }}>{n.created_at?.slice(0, 16).replace("T", " ")}</td>
                      <td style={{ padding: "8px 8px", borderBottom: "1px solid #d8dee6", fontSize: 13, textAlign: "right" }}>
                        <Link href={`/dashboard/wendy/notices/${n.id}`}>
                          <button className="button small" style={{ border: "1px solid #d8dee6", background: "#fff", borderRadius: 8, padding: "6px 8px", fontSize: 12, fontWeight: 700, cursor: "pointer" }}>查看</button>
                        </Link>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </section>

      {/* 分页 */}
      {total > 20 && (
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <span style={{ color: "#667085", fontSize: 13 }}>共 {total} 條</span>
          <div style={{ display: "flex", gap: 8 }}>
            <button disabled={page <= 1} onClick={() => setPage(page - 1)} className="button small" style={{ border: "1px solid #d8dee6", background: "#fff", borderRadius: 8, padding: "6px 8px", fontSize: 12, fontWeight: 700, cursor: "pointer", opacity: page <= 1 ? 0.4 : 1 }}>上一頁</button>
            <button disabled={page * 20 >= total} onClick={() => setPage(page + 1)} className="button small" style={{ border: "1px solid #d8dee6", background: "#fff", borderRadius: 8, padding: "6px 8px", fontSize: 12, fontWeight: 700, cursor: "pointer", opacity: page * 20 >= total ? 0.4 : 1 }}>下一頁</button>
          </div>
        </div>
      )}
    </>
  );
}

export default function NoticeListPage() {
  return (
    <Suspense fallback={<div style={{ padding: 20, textAlign: "center", color: "#667085" }}>載入中...</div>}>
      <NoticeListContent />
    </Suspense>
  );
}
