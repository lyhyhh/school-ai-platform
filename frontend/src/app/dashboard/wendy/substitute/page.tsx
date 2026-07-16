"use client";

import { useState, useEffect, useCallback } from "react";
import { substituteApi, leaveApi, teacherApi } from "@/lib/api";

type Tab = "match" | "teachers" | "timetable" | "leaves";

export default function SubstitutePage() {
  const today = new Date().toISOString().slice(0, 10);
  const [tab, setTab] = useState<Tab>("match");
  const [date, setDate] = useState(today);
  const [results, setResults] = useState<any[]>([]);
  const [arrangements, setArrangements] = useState<any[]>([]);
  const [teachers, setTeachers] = useState<any[]>([]);
  const [leaves, setLeaves] = useState<any[]>([]);
  const [timetable, setTimetable] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [matchDone, setMatchDone] = useState(false);

  // Teacher form
  const [showTeacherForm, setShowTeacherForm] = useState(false);
  const [tf, setTf] = useState({ name: "", subjects: "", periods_per_week: 16 });

  // Leave form
  const [showLeaveForm, setShowLeaveForm] = useState(false);
  const [lf, setLf] = useState({ teacher_id: 0, start_date: today, end_date: today, reason: "公假" });

  const fetchData = useCallback(async () => {
    try {
      const [tData, lData, aData, ttData] = await Promise.all([
        teacherApi.list(), leaveApi.list(), substituteApi.arrangements(date),
        fetch("http://localhost:8000/api/v1/wendy/timetable").then(r => r.json()).then(d => d.data || []),
      ]);
      setTeachers(tData.items);
      setLeaves(lData.items);
      setArrangements(aData.items);
      setTimetable(ttData);
    } catch {}
  }, [date]);

  useEffect(() => { fetchData(); }, [fetchData]);

  const handleMatch = async () => {
    setLoading(true); setMatchDone(true);
    try {
      const r = await substituteApi.match(date);
      setResults(r);
      const a = await substituteApi.arrangements(date);
      setArrangements(a.items);
    } catch (e) { alert(e instanceof Error ? e.message : "匹配失败"); }
    finally { setLoading(false); }
  };

  const handleAssign = async (subId: number, teacherId: number) => {
    try { await substituteApi.assign(subId, teacherId); fetchData(); }
    catch (e) { alert(e instanceof Error ? e.message : "操作失败"); }
  };

  const handleCancel = async (subId: number) => {
    if (!confirm("确定取消此代课安排？")) return;
    try {
      const resp = await fetch(`http://localhost:8000/api/v1/wendy/substitute/arrangements/${subId}/cancel`, { method: "POST" });
      if (!resp.ok) throw new Error("取消失败");
      fetchData();
    } catch (e) { alert(e instanceof Error ? e.message : "操作失败"); }
  };

  const handleConfirm = async (subId: number) => {
    try {
      const resp = await fetch(`http://localhost:8000/api/v1/wendy/substitute/arrangements/${subId}/confirm`, { method: "POST" });
      if (!resp.ok) throw new Error("确认失败");
      fetchData();
    } catch (e) { alert(e instanceof Error ? e.message : "操作失败"); }
  };

  const createTeacher = async () => {
    if (!tf.name.trim()) return;
    try {
      await teacherApi.create({ name: tf.name, subjects: tf.subjects.split(/[,，]/).map((s: string) => s.trim()).filter(Boolean), periods_per_week: tf.periods_per_week });
      setShowTeacherForm(false); setTf({ name: "", subjects: "", periods_per_week: 16 }); fetchData();
    } catch (e) { alert(e instanceof Error ? e.message : "创建失败"); }
  };

  const createLeave = async () => {
    if (!lf.teacher_id) return;
    try { await leaveApi.create(lf); setShowLeaveForm(false); fetchData(); }
    catch (e) { alert(e instanceof Error ? e.message : "创建失败"); }
  };

  const pendingArr = arrangements.filter((s: any) => s.status === "pending");
  const assignedArr = arrangements.filter((s: any) => s.status !== "pending");

  return (
    <>
      <section style={{ display: "flex", justifyContent: "space-between", gap: 12, alignItems: "center" }}>
        <div>
          <p style={{ margin: "0 0 4px", color: "#a55b2a", fontSize: 13, fontWeight: 700 }}>WENDY / 代課安排</p>
          <h2 style={{ margin: 0, fontSize: 22 }}>代課安排</h2>
          <p style={{ margin: "4px 0 0", color: "#667085" }}>教師管理、請假登記、智能匹配代課</p>
        </div>
      </section>

      {/* 标签页 */}
      <div style={{ display: "flex", gap: 6 }}>
        {[{k:"match",l:"🎯 代課匹配"},{k:"teachers",l:"👨‍🏫 教師管理"},{k:"timetable",l:"📅 課表"},{k:"leaves",l:"📋 請假記錄"}].map(t => (
          <button key={t.k} onClick={() => setTab(t.k as Tab)}
            className="button small"
            style={{ border: tab === t.k ? "1px solid #23675f" : "1px solid #d8dee6", background: tab === t.k ? "#23675f" : "#fff", color: tab === t.k ? "#fff" : "#667085", borderRadius: 8, padding: "6px 10px", fontSize: 12, fontWeight: 700, cursor: "pointer" }}>
            {t.l}
          </button>
        ))}
      </div>

      {/* ─── 匹配 Tab ────────────────────────── */}
      {tab === "match" && (
        <>
          <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
            <input type="date" value={date} onChange={e => setDate(e.target.value)}
              style={{ border: "1px solid #d8dee6", borderRadius: 8, padding: "8px 9px", fontSize: 13 }} />
            <button onClick={handleMatch} disabled={loading} className="button primary"
              style={{ border: "1px solid #23675f", background: "#23675f", color: "#fff", borderRadius: 8, padding: "8px 11px", fontWeight: 700, cursor: "pointer" }}>
              {loading ? "匹配中..." : "🔄 執行匹配"}
            </button>
          </div>

          {matchDone && results.length === 0 && !loading && (
            <div className="panel" style={{ background: "#fff", border: "1px solid #d8dee6", borderRadius: 8, padding: 40, textAlign: "center", color: "#667085" }}>
              <p>當天沒有教師請假，或請假教師當天無課節。</p>
            </div>
          )}

          {results.map((res) => {
            const pendingSub = arrangements.find((s: any) => s.period === res.period && s.absent_teacher_id === res.absent_teacher_id && s.status === "pending");
            return (
              <div key={`${res.period}-${res.absent_teacher_id}`} className="panel"
                style={{ background: "#fff", border: "1px solid #d8dee6", borderRadius: 8, padding: 16, boxShadow: "0 10px 30px rgba(16,24,40,0.08)" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
                  <div><strong style={{ fontSize: 15 }}>{res.period_label} {res.subject} · {res.class_name}</strong><span style={{ color: "#667085", fontSize: 13, marginLeft: 8 }}>請假：{res.absent_teacher}</span></div>
                  <span className="pill warning" style={{ background: "#fffaeb", color: "#936a00", borderRadius: 999, padding: "3px 7px", fontSize: 11, fontWeight: 700 }}>待處理</span>
                </div>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(3, minmax(0, 1fr))", gap: 8, marginBottom: 12 }}>
                  {res.candidates.map((cand: any, idx: number) => {
                    const medals = ["🥇", "🥈", "🥉"];
                    const reasons = typeof cand.reason === "string" ? cand.reason.split("+") : [];
                    return (
                      <div key={cand.teacher_id} style={{ border: "1px solid #d8dee6", borderRadius: 8, padding: 10, background: idx === 0 ? "#f6fbfa" : "#fff" }}>
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
                          <strong style={{ fontSize: 14 }}>{medals[idx]} {cand.teacher_name}</strong>
                          <strong style={{ color: "#23675f", fontSize: 16 }}>{cand.score}分</strong>
                        </div>
                        <div style={{ display: "flex", flexWrap: "wrap", gap: 3, marginBottom: 6 }}>
                          {reasons.map((r: string, i: number) => (
                            <span key={i} style={{ background: "#ecfdf3", color: "#027a48", borderRadius: 999, padding: "2px 5px", fontSize: 10, fontWeight: 700 }}>{r}</span>
                          ))}
                        </div>
                        <div style={{ fontSize: 11, color: "#667085" }}>教擔 {cand.details?.teaching_load_value || "—"}節 · 本月代課 {cand.details?.month_sub_count || 0}次</div>
                        <button onClick={() => pendingSub && handleAssign(pendingSub.id, cand.teacher_id)} disabled={!pendingSub}
                          style={{ marginTop: 8, width: "100%", border: "1px solid #23675f", background: "#23675f", color: "#fff", borderRadius: 8, padding: "6px 8px", fontSize: 12, fontWeight: 700, cursor: "pointer", opacity: pendingSub ? 1 : 0.4 }}>
                          確認 {cand.teacher_name}
                        </button>
                      </div>
                    );
                  })}
                </div>
              </div>
            );
          })}

          {assignedArr.length > 0 && (
            <div className="panel" style={{ background: "#fff", border: "1px solid #d8dee6", borderRadius: 8, padding: 12 }}>
              <h3 style={{ margin: "0 0 8px", fontSize: 14, color: "#027a48" }}>✓ 已確認 ({assignedArr.length})</h3>
              {assignedArr.map((s: any) => {
                const abs = teachers.find((t: any) => t.id === s.absent_teacher_id);
                const sub = teachers.find((t: any) => t.id === s.substitute_teacher_id);
                return (
                  <div key={s.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "6px 10px", background: "#f6fbfa", borderRadius: 6, border: "1px solid #abefc6", marginBottom: 4 }}>
                    <span style={{ fontSize: 13 }}>第{s.period}节 {s.subject} {s.class_name} — {abs?.name||"未知"} → <strong>{sub?.name||"未知"}</strong></span>
                    {s.status === "assigned" ? (
                      <div style={{display:"flex",gap:4}}>
                        <button onClick={() => handleConfirm(s.id)} style={{border:"1px solid #027a48",background:"#ecfdf3",color:"#027a48",borderRadius:6,padding:"4px 8px",fontSize:11,fontWeight:700,cursor:"pointer"}}>✓ 確認</button>
                        <button onClick={() => handleCancel(s.id)} style={{border:"1px solid #fecdca",background:"#fef3f2",color:"#b42318",borderRadius:6,padding:"4px 8px",fontSize:11,fontWeight:700,cursor:"pointer"}}>✕ 取消</button>
                      </div>
                    ) : (
                      <div style={{display:"flex",gap:4,alignItems:"center"}}>
                        <span style={{ background: "#ecfdf3", color: "#027a48", borderRadius: 999, padding: "2px 6px", fontSize: 11, fontWeight: 700 }}>已完成</span>
                        <button onClick={() => handleCancel(s.id)} style={{border:"1px solid #fecdca",background:"#fff",color:"#b42318",borderRadius:6,padding:"4px 8px",fontSize:11,fontWeight:600,cursor:"pointer"}}>取消</button>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </>
      )}

      {/* ─── 教师管理 Tab ─────────────────────── */}
      {tab === "teachers" && (
        <>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <span style={{ color: "#667085", fontSize: 13 }}>共 {teachers.length} 位教師</span>
            <button onClick={() => setShowTeacherForm(true)} className="button small primary"
              style={{ border: "1px solid #23675f", background: "#23675f", color: "#fff", borderRadius: 8, padding: "6px 10px", fontSize: 12, fontWeight: 700, cursor: "pointer" }}>＋ 新增教師</button>
          </div>

          {showTeacherForm && (
            <div className="panel" style={{ background: "#fffaeb", border: "1px solid #fedf89", borderRadius: 8, padding: 12 }}>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 80px", gap: 8, marginBottom: 8 }}>
                <div><label style={{ fontSize: 12, color: "#667085" }}>姓名</label><input value={tf.name} onChange={e => setTf({...tf,name:e.target.value})} style={{width:"100%",border:"1px solid #d8dee6",borderRadius:6,padding:"6px 8px",fontSize:13}}/></div>
                <div><label style={{ fontSize: 12, color: "#667085" }}>科目（逗号分隔）</label><input value={tf.subjects} onChange={e => setTf({...tf,subjects:e.target.value})} style={{width:"100%",border:"1px solid #d8dee6",borderRadius:6,padding:"6px 8px",fontSize:13}} placeholder="数学,物理"/></div>
                <div><label style={{ fontSize: 12, color: "#667085" }}>教担</label><input type="number" value={tf.periods_per_week} onChange={e => setTf({...tf,periods_per_week:Number(e.target.value)})} style={{width:"100%",border:"1px solid #d8dee6",borderRadius:6,padding:"6px 8px",fontSize:13}}/></div>
              </div>
              <div style={{ display: "flex", gap: 6 }}>
                <button onClick={() => setShowTeacherForm(false)} className="button small" style={{border:"1px solid #d8dee6",background:"#fff",borderRadius:6,padding:"4px 8px",fontSize:12,cursor:"pointer"}}>取消</button>
                <button onClick={createTeacher} className="button small primary" style={{border:"1px solid #23675f",background:"#23675f",color:"#fff",borderRadius:6,padding:"4px 8px",fontSize:12,fontWeight:700,cursor:"pointer"}}>保存</button>
              </div>
            </div>
          )}

          <table style={{ width: "100%", borderCollapse: "collapse" }}>
            <thead><tr>
              <th style={{padding:"6px 8px",textAlign:"left",borderBottom:"1px solid #d8dee6",color:"#344054",background:"#f8fafc",fontSize:12}}>姓名</th>
              <th style={{padding:"6px 8px",textAlign:"left",borderBottom:"1px solid #d8dee6",color:"#344054",background:"#f8fafc",fontSize:12}}>科目</th>
              <th style={{padding:"6px 8px",textAlign:"left",borderBottom:"1px solid #d8dee6",color:"#344054",background:"#f8fafc",fontSize:12}}>教担</th>
              <th style={{padding:"6px 8px",textAlign:"left",borderBottom:"1px solid #d8dee6",color:"#344054",background:"#f8fafc",fontSize:12}}>优先</th>
            </tr></thead>
            <tbody>
              {teachers.map((t: any) => (
                <tr key={t.id}>
                  <td style={{padding:"6px 8px",borderBottom:"1px solid #d8dee6",fontSize:13,fontWeight:700}}>{t.name}</td>
                  <td style={{padding:"6px 8px",borderBottom:"1px solid #d8dee6",fontSize:13}}>{(t.subjects||[]).join("、")}</td>
                  <td style={{padding:"6px 8px",borderBottom:"1px solid #d8dee6",fontSize:13}}>{t.periods_per_week}节</td>
                  <td style={{padding:"6px 8px",borderBottom:"1px solid #d8dee6",fontSize:13}}>{t.priority > 0 ? `+${t.priority}` : t.priority < 0 ? t.priority : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}

      {/* ─── 课表 Tab ─────────────────────── */}
      {tab === "timetable" && (
        <>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <span style={{ color: "#667085", fontSize: 13 }}>共 {timetable.length} 條課表記錄</span>
          </div>

          {/* 教师快速筛选 */}
          <div style={{ display: "flex", gap: 4, flexWrap: "wrap", marginBottom: 8 }}>
            <button onClick={() => setTimetable(timetable)} style={{ border: "1px solid #d8dee6", background: "#23675f", color: "#fff", borderRadius: 6, padding: "4px 8px", fontSize: 11, fontWeight: 600, cursor: "pointer" }}>全部</button>
            {teachers.map((t: any) => (
              <button key={t.id} onClick={async () => {
                const r = await fetch(`http://localhost:8000/api/v1/wendy/timetable?teacher_id=${t.id}`).then(x => x.json());
                setTimetable(r.data || []);
              }} style={{ border: "1px solid #d8dee6", background: "#fff", borderRadius: 6, padding: "4px 8px", fontSize: 11, cursor: "pointer" }}>{t.name}</button>
            ))}
          </div>

          {/* 课表网格 */}
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
              <thead>
                <tr>
                  <th style={{ padding: "6px 8px", borderBottom: "1px solid #d8dee6", background: "#f8fafc", color: "#344054", textAlign: "center" }}>節次</th>
                  {["週一","週二","週三","週四","週五"].map(d => (
                    <th key={d} style={{ padding: "6px 8px", borderBottom: "1px solid #d8dee6", background: "#f8fafc", color: "#344054", textAlign: "center" }}>{d}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {[1,2,3,4,5,6,7,8].map(period => {
                  const dayCols = [1,2,3,4,5].map(dow => {
                    const entries = timetable.filter((tt: any) => tt.day_of_week === dow && tt.period === period);
                    return entries.length > 0
                      ? entries.map((e: any) => {
                          const t = teachers.find((tx: any) => tx.id === e.teacher_id);
                          return `${e.class_name} ${e.subject}\n${t?.name||""}`;
                        }).join("\n")
                      : "";
                  });
                  return (
                    <tr key={period}>
                      <td style={{ padding: "6px 8px", borderBottom: "1px solid #eaecf0", textAlign: "center", fontWeight: 600, color: "#667085", background: "#fafbfc" }}>第{period}節</td>
                      {dayCols.map((cell, ci) => (
                        <td key={ci} style={{ padding: "4px 6px", borderBottom: "1px solid #eaecf0", whiteSpace: "pre-line", fontSize: 11, verticalAlign: "top", lineHeight: 1.4 }}>
                          {cell || ""}
                        </td>
                      ))}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </>
      )}

      {/* ─── 请假管理 Tab ─────────────────────── */}
      {tab === "leaves" && (
        <>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <span style={{ color: "#667085", fontSize: 13 }}>共 {leaves.length} 條請假</span>
            <button onClick={() => setShowLeaveForm(true)} className="button small primary"
              style={{ border: "1px solid #23675f", background: "#23675f", color: "#fff", borderRadius: 8, padding: "6px 10px", fontSize: 12, fontWeight: 700, cursor: "pointer" }}>＋ 新增請假</button>
          </div>

          {showLeaveForm && (
            <div className="panel" style={{ background: "#fffaeb", border: "1px solid #fedf89", borderRadius: 8, padding: 12 }}>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr 100px", gap: 8, marginBottom: 8 }}>
                <div><label style={{fontSize:12,color:"#667085"}}>教師</label>
                  <select value={lf.teacher_id} onChange={e => setLf({...lf,teacher_id:Number(e.target.value)})} style={{width:"100%",border:"1px solid #d8dee6",borderRadius:6,padding:"6px 8px",fontSize:13}}>
                    <option value={0}>選擇教師</option>
                    {teachers.map((t: any) => <option key={t.id} value={t.id}>{t.name}</option>)}
                  </select>
                </div>
                <div><label style={{fontSize:12,color:"#667085"}}>開始</label><input type="date" value={lf.start_date} onChange={e => setLf({...lf,start_date:e.target.value})} style={{width:"100%",border:"1px solid #d8dee6",borderRadius:6,padding:"6px 8px",fontSize:13}}/></div>
                <div><label style={{fontSize:12,color:"#667085"}}>結束</label><input type="date" value={lf.end_date} onChange={e => setLf({...lf,end_date:e.target.value})} style={{width:"100%",border:"1px solid #d8dee6",borderRadius:6,padding:"6px 8px",fontSize:13}}/></div>
                <div><label style={{fontSize:12,color:"#667085"}}>原因</label>
                  <select value={lf.reason} onChange={e => setLf({...lf,reason:e.target.value})} style={{width:"100%",border:"1px solid #d8dee6",borderRadius:6,padding:"6px 8px",fontSize:13}}>
                    <option>公假</option><option>病假</option><option>事假</option>
                  </select>
                </div>
              </div>
              <div style={{display:"flex",gap:6}}>
                <button onClick={() => setShowLeaveForm(false)} className="button small" style={{border:"1px solid #d8dee6",background:"#fff",borderRadius:6,padding:"4px 8px",fontSize:12,cursor:"pointer"}}>取消</button>
                <button onClick={createLeave} className="button small primary" style={{border:"1px solid #23675f",background:"#23675f",color:"#fff",borderRadius:6,padding:"4px 8px",fontSize:12,fontWeight:700,cursor:"pointer"}}>保存</button>
              </div>
            </div>
          )}

          <table style={{width:"100%",borderCollapse:"collapse"}}>
            <thead><tr>
              <th style={{padding:"6px 8px",textAlign:"left",borderBottom:"1px solid #d8dee6",color:"#344054",background:"#f8fafc",fontSize:12}}>教師</th>
              <th style={{padding:"6px 8px",textAlign:"left",borderBottom:"1px solid #d8dee6",color:"#344054",background:"#f8fafc",fontSize:12}}>日期</th>
              <th style={{padding:"6px 8px",textAlign:"left",borderBottom:"1px solid #d8dee6",color:"#344054",background:"#f8fafc",fontSize:12}}>原因</th>
            </tr></thead>
            <tbody>
              {leaves.map((l: any) => {
                const t = teachers.find((t2: any) => t2.id === l.teacher_id);
                return (
                  <tr key={l.id}>
                    <td style={{padding:"6px 8px",borderBottom:"1px solid #d8dee6",fontSize:13,fontWeight:700}}>{t?.name||"未知"}</td>
                    <td style={{padding:"6px 8px",borderBottom:"1px solid #d8dee6",fontSize:13}}>{l.start_date} ~ {l.end_date}</td>
                    <td style={{padding:"6px 8px",borderBottom:"1px solid #d8dee6",fontSize:13}}>{l.reason}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </>
      )}
    </>
  );
}
