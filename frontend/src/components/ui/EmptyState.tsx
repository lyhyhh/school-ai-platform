"use client";

interface Props {
  icon?: string;
  title: string;
  description?: string;
  action?: React.ReactNode;
}

export default function EmptyState({ icon = "◎", title, description, action }: Props) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl py-16"
      style={{ background: "#FFFFFF", border: "1px solid #D8DEE6" }}>
      <span className="text-4xl" style={{ color: "#D8DEE6" }}>{icon}</span>
      <p className="mt-3 text-sm font-medium" style={{ color: "#1D2939" }}>{title}</p>
      {description && <p className="mt-1 text-xs" style={{ color: "#667085" }}>{description}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}
