"use client";

import { ReactNode } from "react";

interface Column {
  key: string;
  label: string;
  render?: (row: any) => ReactNode;
  className?: string;
}

interface Props {
  columns: Column[];
  data: any[];
  loading?: boolean;
  empty?: ReactNode;
  onRowClick?: (row: any) => void;
}

export default function DataTable({ columns, data, loading, empty, onRowClick }: Props) {
  if (loading) {
    return (
      <div className="rounded-xl p-6" style={{ background: "#FFFFFF", border: "1px solid #D8DEE6" }}>
        <div className="space-y-3">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-10 animate-pulse rounded-lg" style={{ background: "#F6F7F9" }} />
          ))}
        </div>
      </div>
    );
  }

  if (data.length === 0) {
    return <>{empty}</>;
  }

  return (
    <div className="rounded-xl overflow-hidden" style={{ background: "#FFFFFF", border: "1px solid #D8DEE6" }}>
      <table className="w-full text-sm">
        <thead>
          <tr style={{ background: "#F6F7F9" }}>
            {columns.map((col) => (
              <th key={col.key} className={`px-4 py-3 text-left font-medium ${col.className || ""}`}
                style={{ color: "#667085" }}>
                {col.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y" style={{ borderColor: "#EAECF0" }}>
          {data.map((row, i) => (
            <tr key={row.id || i}
              className={`transition-all ${onRowClick ? "cursor-pointer hover:bg-[#F6F7F9]" : ""}`}
              onClick={() => onRowClick?.(row)}>
              {columns.map((col) => (
                <td key={col.key} className={`px-4 py-3 ${col.className || ""}`}
                  style={{ color: "#1D2939" }}>
                  {col.render ? col.render(row) : row[col.key]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
