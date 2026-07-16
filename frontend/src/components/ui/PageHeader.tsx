"use client";

interface Props {
  title: string;
  description?: string;
  actions?: React.ReactNode;
}

export default function PageHeader({ title, description, actions }: Props) {
  return (
    <div className="mb-6 flex items-center justify-between">
      <div>
        <h1 className="text-xl font-bold" style={{ color: "#1D2939" }}>{title}</h1>
        {description && (
          <p className="mt-1 text-sm" style={{ color: "#667085" }}>{description}</p>
        )}
      </div>
      {actions && <div className="flex gap-2">{actions}</div>}
    </div>
  );
}
