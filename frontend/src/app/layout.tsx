import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "培英中学 AI 教务平台",
  description: "校务处 AI 辅助管理平台",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-HK">
      <body>{children}</body>
    </html>
  );
}
