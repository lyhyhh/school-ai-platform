"use client";

import { useState, useEffect, useCallback } from "react";

const API_BASE = "http://localhost:8000/api/v1";
const MONTH_NAMES = ["一月","二月","三月","四月","五月","六月","七月","八月","九月","十月","十一月","十二月"];
const DAY_NAMES = ["一","二","三","四","五","六","日"];

const TYPE_STYLE: Record<string, { label: string; dot: string; bar: string; bg: string }> = {
  "公假": { label: "公假", dot: "#155eef", bar: "#155eef", bg: "#eef4ff" },
  "病假": { label: "病假", dot: "#b42318", bar: "#b42318", bg: "#fef3f2" },
  "事假": { label: "事假", dot: "#027a48", bar: "#027a48", bg: "#ecfdf3" },
  "代课": { label: "代課", dot: "#a55b2a", bar: "#a55b2a", bg: "#fffaeb" },
  "其他": { label: "其他", dot: "#667085", bar: "#667085", bg: "#f6f7f9" },
};

export default function CalendarPage() {
  const now = new Date();
  const [year, setYear] = useState(now.getFullYear());
  const [month, setMonth] = useState(now.getMonth() + 1);
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  const fetchCalendar = useCallback(async () => {
    setLoading(true);
    try {
      const r = await fetch(`${API_BASE}/wendy/calendar/${year}/${month}`);
      const d = await r.json();
      setData(d.data);
    } catch {} finally { setLoading(false); }
  }, [year, month]);

  useEffect(() => { fetchCalendar(); }, [fetchCalendar]);

  const prevMonth = () => { if (month === 1) { setYear(y => y - 1); setMonth(12); } else { setMonth(m => m - 1); }};
  const nextMonth = () => { if (month === 12) { setYear(y => y + 1); setMonth(1); } else { setMonth(m => m + 1); }};

  const goToday = () => { const d = new Date(); setYear(d.getFullYear()); setMonth(d.getMonth() + 1); };

  const firstDow = data ? new Date(year, month - 1, 1).getDay() : 0;
  const adjustedFirstDay = firstDow === 0 ? 6 : firstDow - 1;

  const stats = data?.statistics;
  const hasStats = stats && (stats.sub_count > 0 || Object.values(stats.leave_days || {}).some((v: any) => v > 0));

  return (
    <div style={{ maxWidth: 960, margin: "0 auto" }}>
      {/* ─── 顶部导航 ─── */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
        <div>
          <p style={{ margin: "0 0 2px", color: "#a55b2a", fontSize: 12, fontWeight: 700 }}>WENDY / 月曆</p>
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <h2 style={{ margin: 0, fontSize: 20, fontWeight: 700 }}>{year}年 {MONTH_NAMES[month - 1]}</h2>
          </div>
        </div>
        <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
          <button onClick={prevMonth} style={{ border: "1px solid #d8dee6", background: "#fff", borderRadius: 6, padding: "6px 10px", fontSize: 13, cursor: "pointer", fontWeight: 600 }}>◀</button>
          <button onClick={goToday} style={{ border: "1px solid #23675f", background: "#fff", color: "#23675f", borderRadius: 6, padding: "6px 12px", fontSize: 13, cursor: "pointer", fontWeight: 600 }}>今天</button>
          <button onClick={nextMonth} style={{ border: "1px solid #d8dee6", background: "#fff", borderRadius: 6, padding: "6px 10px", fontSize: 13, cursor: "pointer", fontWeight: 600 }}>▶</button>
          <div style={{ width: 1, height: 24, background: "#d8dee6", margin: "0 4px" }} />
          <a href={`http://localhost:8000/api/v1/wendy/export/calendar/${year}/${month}/xlsx`} target="_blank">
            <button style={{ border: "1px solid #23675f", background: "#23675f", color: "#fff", borderRadius: 6, padding: "6px 12px", fontSize: 13, cursor: "pointer", fontWeight: 600 }}>📊 匯出</button>
          </a>
        </div>
      </div>

      {/* ─── 图例 ─── */}
      <div style={{ display: "flex", gap: 20, marginBottom: 12, fontSize: 12, alignItems: "center" }}>
        {Object.entries(TYPE_STYLE).map(([k, v]) => (
          <div key={k} style={{ display: "flex", alignItems: "center", gap: 5 }}>
            <span style={{ width: 8, height: 8, borderRadius: "50%", background: v.dot, display: "inline-block" }} />
            <span style={{ color: "#667085" }}>{v.label}</span>
          </div>
        ))}
        <div style={{ flex: 1 }} />
        {hasStats && (
          <span style={{ color: "#98a2b3", fontSize: 12 }}>
            {Object.entries(stats.leave_days || {}).filter(([_, v]) => (v as number) > 0).map(([k, v]) => `${k} ${v}天`).join(" · ")}
            {stats.sub_count > 0 && ` · 代課 ${stats.sub_count}節`}
          </span>
        )}
      </div>

      {/* ─── 月历网格 ─── */}
      <div style={{
        display: "grid", gridTemplateColumns: "repeat(7, 1fr)",
        background: "#eaecf0", border: "1px solid #eaecf0",
        borderRadius: 10, overflow: "hidden",
        boxShadow: "0 2px 8px rgba(16,24,40,0.06)",
      }}>
        {/* 星期头 */}
        {DAY_NAMES.map((d, i) => (
          <div key={d} style={{
            padding: "10px 4px", textAlign: "center", fontSize: 11, fontWeight: 700,
            color: i >= 5 ? "#b42318" : "#475467", background: "#f9fafb",
            borderBottom: "1px solid #eaecf0",
          }}>{d}</div>
        ))}

        {loading ? (
          <div style={{ gridColumn: "1 / -1", padding: 60, textAlign: "center", color: "#98a2b3", background: "#fff", fontSize: 14 }}>載入中⋯</div>
        ) : !data ? (
          <div style={{ gridColumn: "1 / -1", padding: 60, textAlign: "center", color: "#98a2b3", background: "#fff" }}>暫無數據</div>
        ) : (
          <>
            {Array.from({ length: adjustedFirstDay }).map((_, i) => (
              <div key={`e-${i}`} style={{ background: "#fcfcfd", minHeight: 90 }} />
            ))}
            {data.days.map((day: any) => {
              const isToday = day.is_today;
              const isWeekend = day.is_weekend;
              const hasEvent = day.has_event;
              const allEvents = [
                ...(day.leaves || []).map((l: any) => ({ ...l, _type: "leave" })),
                ...(day.substitutes || []).map((s: any) => ({ ...s, _type: "sub" })),
              ];

              return (
                <div key={day.day} style={{
                  background: isToday ? "#f5faff" : isWeekend ? "#fafbfc" : "#fff",
                  minHeight: 90, padding: "6px 5px",
                  borderRight: "1px solid #eaecf0",
                  borderBottom: "1px solid #eaecf0",
                  position: "relative",
                }}>
                  {/* 日期号 */}
                  <div style={{
                    display: "inline-flex", width: 24, height: 24, alignItems: "center", justifyContent: "center",
                    borderRadius: "50%", fontSize: 12, fontWeight: isToday ? 700 : 500,
                    background: isToday ? "#155eef" : "transparent",
                    color: isToday ? "#fff" : isWeekend ? "#b42318" : "#1d2939",
                    marginBottom: 4,
                  }}>{day.day}</div>

                  {/* 事件列表 */}
                  {allEvents.length > 0 && (
                    <div style={{ display: "flex", flexDirection: "column", gap: 2 }}>
                      {allEvents.slice(0, 3).map((e: any, i: number) => {
                        const type = e._type === "sub" ? "代课" : (e.type || "其他");
                        const st = TYPE_STYLE[type] || TYPE_STYLE["其他"];
                        const label = e._type === "sub"
                          ? `${e.absent_teacher_name}→${e.substitute_teacher_name}`
                          : e.teacher_name;
                        return (
                          <div key={i} style={{
                            fontSize: 10, lineHeight: 1.3, padding: "2px 4px",
                            borderRadius: 3, background: st.bg,
                            borderLeft: `2.5px solid ${st.bar}`,
                            color: "#1d2939", fontWeight: 500,
                            overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap",
                          }}>
                            {label}
                          </div>
                        );
                      })}
                      {allEvents.length > 3 && (
                        <div style={{ fontSize: 10, color: "#98a2b3", paddingLeft: 2 }}>
                          +{allEvents.length - 3} 更多
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </>
        )}
      </div>

      {/* ─── 统计面板 ─── */}
      {hasStats && (
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, marginTop: 16 }}>
          {/* 请假统计 */}
          <div style={{ background: "#fff", border: "1px solid #eaecf0", borderRadius: 10, padding: 14 }}>
            <h3 style={{ margin: "0 0 10px", fontSize: 13, fontWeight: 600, color: "#344054" }}>📋 請假統計</h3>
            <div style={{ display: "grid", gap: 6 }}>
              {Object.entries(TYPE_STYLE).filter(([k]) => k !== "代课" && k !== "其他").map(([k, v]) => {
                const count = (stats.leave_days || {})[k] || 0;
                const maxVal = Math.max(...Object.values(stats.leave_days || {}).map(Number), 1);
                const pct = maxVal > 0 ? (count / maxVal) * 100 : 0;
                return (
                  <div key={k}>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12, marginBottom: 3 }}>
                      <span style={{ color: "#667085" }}>{v.label}</span>
                      <strong style={{ color: v.dot }}>{count} 天</strong>
                    </div>
                    <div style={{ height: 6, background: "#f2f4f7", borderRadius: 3, overflow: "hidden" }}>
                      <div style={{ height: "100%", width: `${pct}%`, background: v.dot, borderRadius: 3, transition: "width 0.3s" }} />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* 代课统计 */}
          <div style={{ background: "#fff", border: "1px solid #eaecf0", borderRadius: 10, padding: 14 }}>
            <h3 style={{ margin: "0 0 10px", fontSize: 13, fontWeight: 600, color: "#344054" }}>🔄 代課摘要</h3>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 10 }}>
              {[
                { label: "代課總節數", value: stats.sub_count, color: "#a55b2a" },
                { label: "請假教師", value: stats.absent_teachers, color: "#667085" },
              ].map(s => (
                <div key={s.label} style={{ background: "#f9fafb", borderRadius: 6, padding: "8px 10px", textAlign: "center" }}>
                  <div style={{ fontSize: 11, color: "#667085" }}>{s.label}</div>
                  <div style={{ fontSize: 20, fontWeight: 700, color: s.color }}>{s.value}</div>
                </div>
              ))}
            </div>
            {stats.sub_ranking?.length > 0 && (
              <>
                <div style={{ fontSize: 11, color: "#667085", marginBottom: 6 }}>代課教師排行</div>
                {stats.sub_ranking.slice(0, 5).map((r: any, i: number) => (
                  <div key={r.teacher_id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "4px 0", borderBottom: i < Math.min(4, stats.sub_ranking.length - 1) ? "1px solid #f2f4f7" : "none" }}>
                    <span style={{ fontSize: 12 }}>{["🥇","🥈","🥉"][i] || "🏅"} {r.teacher_name}</span>
                    <strong style={{ fontSize: 12, color: "#23675f" }}>{r.count} 節</strong>
                  </div>
                ))}
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
