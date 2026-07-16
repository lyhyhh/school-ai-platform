"use client";

interface Props {
  label: string;
  color?: string;
  bg?: string;
}

const STATUS_MAP: Record<string, { label: string; color: string; bg: string }> = {
  draft: { label: "草稿", color: "#667085", bg: "#F6F7F9" },
  pending_review: { label: "待上级审批", color: "#936A00", bg: "#FFFAEB" },
  pending_principal: { label: "待校长审批", color: "#936A00", bg: "#FFFAEB" },
  approved: { label: "已通过", color: "#027A48", bg: "#ECFDF5" },
  rejected: { label: "已驳回", color: "#B42318", bg: "#FEF3F2" },
  sent: { label: "已发送", color: "#175CD3", bg: "#EFF8FF" },
};

export default function StatusBadge({ label, color, bg }: Props) {
  const cfg = STATUS_MAP[label] || { label, color: color || "#667085", bg: bg || "#F6F7F9" };
  return (
    <span className="inline-block rounded-full px-2.5 py-0.5 text-xs font-medium"
      style={{ background: cfg.bg, color: cfg.color }}>
      {cfg.label}
    </span>
  );
}

export { STATUS_MAP };
