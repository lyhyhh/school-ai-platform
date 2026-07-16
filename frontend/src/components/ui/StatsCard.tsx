"use client";

interface Props {
  label: string;
  value: number | string;
  color?: string;
  bg?: string;
  onClick?: () => void;
}

export default function StatsCard({ label, value, color = "#667085", bg = "#F6F7F9", onClick }: Props) {
  const Comp = onClick ? "button" : "div";
  return (
    <Comp onClick={onClick}
      className="rounded-xl p-4 transition-all hover:-translate-y-0.5"
      style={{ background: bg, border: "1px solid #D8DEE6", cursor: onClick ? "pointer" : undefined }}>
      <p className="text-xs font-medium" style={{ color }}>{label}</p>
      <p className="mt-1 text-2xl font-bold" style={{ color }}>{value}</p>
    </Comp>
  );
}
