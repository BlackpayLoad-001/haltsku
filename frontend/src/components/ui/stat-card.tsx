import type { LucideIcon } from "lucide-react";
import { cn } from "@/lib/utils";
import { formatNumber } from "@/lib/utils";

export interface StatCardProps {
  icon: LucideIcon;
  label: string;
  value: number;
  accent?: "default" | "success" | "danger" | "warning";
  className?: string;
}

const accentStyles = {
  default: {
    icon: "bg-white/[0.06] text-text-primary",
    border: "border-white/[0.04]",
  },
  success: {
    icon: "bg-success/10 text-success",
    border: "border-success/10",
  },
  danger: {
    icon: "bg-danger/10 text-danger",
    border: "border-danger/10",
  },
  warning: {
    icon: "bg-warning/10 text-warning",
    border: "border-warning/10",
  },
};

function StatCard({ icon: Icon, label, value, accent = "default", className }: StatCardProps) {
  const styles = accentStyles[accent];

  return (
    <div
      className={cn(
        "rounded-xl border bg-surface p-5 shadow-card transition-all duration-200 hover:bg-surface-hover",
        styles.border,
        className
      )}
    >
      <div className="flex items-center gap-3 mb-3">
        <div className={cn("flex h-10 w-10 items-center justify-center rounded-lg", styles.icon)}>
          <Icon className="h-5 w-5" />
        </div>
        <span className="text-body-sm text-text-muted font-medium">{label}</span>
      </div>
      <p className="text-display-sm text-text-primary font-bold tracking-tight">
        {formatNumber(value)}
      </p>
    </div>
  );
}

export { StatCard };
