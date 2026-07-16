"use client";

import { useState, useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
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

export default function NoticeDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [notice, setNotice] = useState<NoticeItem | null>(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showEn, setShowEn] = useState(false);
  const [enGenerating, setEnGenerating] = useState(false);

  const fetchNotice = async () => {
    setLoading(true);
    try { setNotice(await noticeApi.get(Number(id))); }
    catch { setError("通告不存在或加載失敗"); }
    finally { setLoading(false); }
  };

  useEffect(() => { fetchNotice(); }, [id]);

  const handleSubmit = async () => {
    if (!notice) return;
    setActionLoading(true);
    try { setNotice(await noticeApi.submit(notice.id)); }
    catch (e) { setError(e instanceof Error ? e.message : "操作失敗"); }
    finally { setActionLoading(false); }
  };

  const handleApprove = async (action: "approve" | "reject", role: string) => {
    if (!notice) return;
    const comment = action === "reject" ? prompt("請輸入駁回原因：") || "需修改" : "";
    setActionLoading(true);
    try { setNotice(await noticeApi.approve(notice.id, action, role, comment)); }
    catch (e) { setError(e instanceof Error ? e.message : "操作失敗"); }
    finally { setActionLoading(false); }
  };

  const handleSend = async () => {
    if (!notice) return;
    setActionLoading(true);
    try { setNotice(await noticeApi.send(notice.id)); }
    catch (e) { setError(e instanceof Error ? e.message : "发送失败"); }
    finally { setActionLoading(false); }
  };

  const handleGenerateEnglish = async () => {
    if (!notice) return;
    setEnGenerating(true);
    setError(null);
    try {
      const updated = await noticeApi.generateEnglish(notice.id);
      setNotice(updated);
      setShowEn(true);
    } catch (e) {
      setError(e instanceof Error ? e.message : "生成英文版失敗");
    } finally {
      setEnGenerating(false);
    }
  };

  if (loading) return <div style={{ padding: 20, textAlign: "center", color: "#667085" }}>載入中...</div>;
  if (error || !notice) return (
    <div className="panel" style={{ background: "#fef3f2", border: "1px solid #fecdca", borderRadius: 8, padding: 16, textAlign: "center" }}>
      <p style={{ color: "#b42318" }}>{error || "通告不存在"}</p>
      <button onClick={() => router.push("/dashboard/wendy/notices")} className="button" style={{ border: "1px solid #d8dee6", background: "#fff", borderRadius: 8, padding: "8px 11px", fontWeight: 700, cursor: "pointer", marginTop: 8 }}>← 返回列表</button>
    </div>
  );

  const cfg = STATUS_MAP[notice.status] || STATUS_MAP.draft;

  return (
    <>
      {/* 返回 */}
      <button onClick={() => router.push("/dashboard/wendy/notices")} className="button ghost" style={{ background: "transparent", border: 0, color: "#667085", cursor: "pointer", textAlign: "left", padding: 0, fontWeight: 400, fontSize: 13 }}>← 返回通告列表</button>

      {/* Topbar */}
      <section style={{ display: "flex", justifyContent: "space-between", gap: 12, alignItems: "flex-start" }}>
        <div>
          <p style={{ margin: "0 0 4px", color: "#a55b2a", fontSize: 13, fontWeight: 700 }}>WENDY / 通告詳情</p>
          <h2 style={{ margin: 0, fontSize: 22 }}>{notice.title}</h2>
          <div style={{ display: "flex", alignItems: "center", gap: 10, marginTop: 6 }}>
            <span className={`pill ${cfg.cls}`} style={{
              display: "inline-flex", alignItems: "center", borderRadius: 999, padding: "3px 7px", fontSize: 11, fontWeight: 700,
              ...(cfg.cls === "warning" ? { background: "#fffaeb", color: "#936a00" } : {}),
              ...(cfg.cls === "good" ? { background: "#ecfdf3", color: "#027a48" } : {}),
              ...(cfg.cls === "danger" ? { background: "#fef3f2", color: "#b42318" } : {}),
              ...(!cfg.cls ? { background: "#eef4ff", color: "#1849a9" } : {}),
            }}>{cfg.label}</span>
            <span style={{ color: "#667085", fontSize: 13 }}>創建人：{notice.created_by} · {notice.created_at?.slice(0, 16).replace("T", " ")}{notice.current_version > 1 ? ` · v${notice.current_version}` : ""}</span>
          </div>
        </div>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          {/* 英文版按钮 */}
          <button onClick={handleGenerateEnglish} disabled={enGenerating} className="button"
            style={{ border: "1px solid #d8dee6", background: "#fff", borderRadius: 8, padding: "8px 11px", fontWeight: 700, cursor: "pointer" }}>
            {enGenerating ? "翻譯中..." : notice.content_en ? "🌐 英文版" : "🌐 生成英文版"}
          </button>

          {notice.status === "draft" && (
            <button onClick={handleSubmit} disabled={actionLoading} className="button primary"
              style={{ border: "1px solid #23675f", background: "#23675f", color: "#fff", borderRadius: 8, padding: "8px 11px", fontWeight: 700, cursor: "pointer" }}>
              {actionLoading ? "提交中..." : "📤 提交審批"}
            </button>
          )}
          {notice.status === "pending_review" && (
            <><button onClick={() => handleApprove("reject", "reviewer")} disabled={actionLoading} className="button"
              style={{ border: "1px solid #d8dee6", background: "#fff", borderRadius: 8, padding: "8px 11px", fontWeight: 700, cursor: "pointer" }}>駁回</button>
            <button onClick={() => handleApprove("approve", "reviewer")} disabled={actionLoading} className="button primary"
              style={{ border: "1px solid #23675f", background: "#23675f", color: "#fff", borderRadius: 8, padding: "8px 11px", fontWeight: 700, cursor: "pointer" }}>✓ 通過（轉校長）</button></>
          )}
          {notice.status === "pending_principal" && (
            <><button onClick={() => handleApprove("reject", "principal")} disabled={actionLoading} className="button"
              style={{ border: "1px solid #d8dee6", background: "#fff", borderRadius: 8, padding: "8px 11px", fontWeight: 700, cursor: "pointer" }}>駁回</button>
            <button onClick={() => handleApprove("approve", "principal")} disabled={actionLoading} className="button primary"
              style={{ border: "1px solid #23675f", background: "#23675f", color: "#fff", borderRadius: 8, padding: "8px 11px", fontWeight: 700, cursor: "pointer" }}>✓ 批准</button></>
          )}
          {/* 导出按钮 */}
          <a href={`http://localhost:8000/api/v1/wendy/export/notices/${notice.id}/word`} target="_blank">
            <button className="button" style={{ border: "1px solid #d8dee6", background: "#fff", borderRadius: 8, padding: "8px 11px", fontWeight: 700, cursor: "pointer" }}>📄 Word</button>
          </a>
          <a href={`http://localhost:8000/api/v1/wendy/export/notices/${notice.id}/pdf`} target="_blank">
            <button className="button" style={{ border: "1px solid #d8dee6", background: "#fff", borderRadius: 8, padding: "8px 11px", fontWeight: 700, cursor: "pointer" }}>📕 PDF</button>
          </a>
          {notice.status === "approved" && (
            <button onClick={handleSend} disabled={actionLoading} className="button primary"
              style={{ border: "1px solid #027a48", background: "#027a48", color: "#fff", borderRadius: 8, padding: "8px 11px", fontWeight: 700, cursor: "pointer" }}>
              {actionLoading ? "发送中..." : "📤 發送"}
            </button>
          )}
        </div>
      </section>

      {/* 中文正文 */}
      <section className="panel" style={{ background: "#fff", border: "1px solid #d8dee6", borderRadius: 8, boxShadow: "0 10px 30px rgba(16,24,40,0.08)", padding: 16 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 10 }}>
          <strong style={{ fontSize: 13, color: "#344054" }}>中文版</strong>
          {notice.content_en && (
            <button onClick={() => setShowEn(!showEn)} className="button small"
              style={{ border: "1px solid #d8dee6", background: "#fff", borderRadius: 8, padding: "4px 8px", fontSize: 11, fontWeight: 700, cursor: "pointer" }}>
              {showEn ? "顯示中文" : "顯示英文"}
            </button>
          )}
        </div>
        <div style={{ whiteSpace: "pre-wrap", fontSize: 13, lineHeight: 1.7, color: "#344054", fontFamily: showEn ? "Arial, sans-serif" : "'Noto Serif SC','SimSun',serif" }}>
          {showEn && notice.content_en ? notice.content_en : notice.content_zh}
        </div>
      </section>

      {/* 错误提示 */}
      {error && <div style={{ border: "1px solid #fecdca", background: "#fef3f2", borderRadius: 8, padding: 12, color: "#b42318", fontSize: 13 }}>{error}</div>}

      {/* 审批信息 */}
      {notice.approver_reviewer && (
        <div style={{ border: "1px solid #fedf89", background: "#fffaeb", borderRadius: 8, padding: 12, display: "grid", gap: 4 }}>
          <strong style={{ fontSize: 13, color: "#936a00" }}>上級審批：{notice.approver_reviewer} · 已通過</strong>
        </div>
      )}
      {notice.status === "approved" && notice.approver_principal && (
        <div style={{ border: "1px solid #abefc6", background: "#ecfdf3", borderRadius: 8, padding: 12, display: "grid", gap: 4 }}>
          <strong style={{ fontSize: 13, color: "#027a48" }}>校長終批：{notice.approver_principal} 已通過</strong>
          {notice.approved_at && <span style={{ fontSize: 12, color: "#667085" }}>{notice.approved_at.slice(0, 16).replace("T", " ")}{notice.approve_comment ? ` · 備註：${notice.approve_comment}` : ""}</span>}
        </div>
      )}
      {notice.status === "rejected" && (
        <div style={{ border: "1px solid #fecdca", background: "#fef3f2", borderRadius: 8, padding: 12 }}>
          <strong style={{ fontSize: 13, color: "#b42318" }}>已駁回{notice.approve_comment ? ` · 原因：${notice.approve_comment}` : ""}</strong>
        </div>
      )}
    </>
  );
}
