"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV_ITEMS = [
  { href: "/dashboard", label: "總覽", icon: "◈" },
  { href: "/dashboard/wendy/notices", label: "家長通告", icon: "◎" },
  { href: "/dashboard/wendy/substitute", label: "代課安排", icon: "△" },
  { href: "/dashboard/wendy/calendar", label: "月曆", icon: "◇" },
];

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();

  return (
    <div className="app-shell" style={{ minHeight: "100vh", display: "grid", gridTemplateColumns: "224px minmax(0, 1fr)" }}>
      {/* 侧边栏 — 严格对齐参考设计 */}
      <aside style={{ background: "#102a2f", color: "#eef7f5", padding: "18px 14px", display: "flex", flexDirection: "column", gap: "18px" }}>
        {/* 品牌标识 */}
        <div style={{ display: "grid", gridTemplateColumns: "40px 1fr", gap: "10px", alignItems: "center" }}>
          <div style={{
            width: 40, height: 40, display: "grid", placeItems: "center",
            background: "#d9ebe7", color: "#123a36", borderRadius: 8, fontWeight: 700
          }}>PY</div>
          <div>
            <div style={{ margin: "0 0 3px", fontSize: 16, fontWeight: 700, letterSpacing: 0 }}>培英 AI 行政</div>
            <div style={{ color: "#a7c3bd", fontSize: 12 }}>Wendy 專屬工作台</div>
          </div>
        </div>

        {/* 导航 */}
        <nav style={{ display: "grid", gap: 5 }}>
          {NAV_ITEMS.map((item) => {
            const active = item.href === "/dashboard"
              ? pathname === "/dashboard"
              : pathname.startsWith(item.href);
            return (
              <Link key={item.href} href={item.href}
                style={{
                  border: 0, color: active ? "#ffffff" : "#dcecea",
                  background: active ? "rgba(255,255,255,0.12)" : "transparent",
                  textAlign: "left", padding: "10px 12px", borderRadius: 8,
                  textDecoration: "none", display: "flex", alignItems: "center", gap: 8,
                }}>
                <span>{item.icon}</span>
                <span style={{ fontSize: 14 }}>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        {/* 底部提示 */}
        <div style={{
          marginTop: "auto", padding: 12, lineHeight: 1.5,
          background: "rgba(255,255,255,0.08)", border: "1px solid rgba(255,255,255,0.12)", borderRadius: 8,
          display: "grid", gap: 8,
        }}>
          <strong style={{ fontSize: 13 }}>目前身份：Wendy</strong>
          <span style={{ fontSize: 12, color: "#a7c3bd" }}>
            只顯示已授權的<b style={{ color: "#eef7f5" }}>通告管理</b>、<b style={{ color: "#eef7f5" }}>代課安排</b>與<b style={{ color: "#eef7f5" }}>月曆</b>功能。
          </span>
        </div>
      </aside>

      {/* 主内容 */}
      <main style={{ padding: 16, display: "grid", gap: 14 }}>{children}</main>
    </div>
  );
}
