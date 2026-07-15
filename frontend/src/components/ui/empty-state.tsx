import { type LucideIcon } from "lucide-react";
import { cn } from "@/lib/utils";

export interface EmptyStateProps {
  icon: LucideIcon;
  title: string;
  description: string;
  action?: React.ReactNode;
  className?: string;
}

function EmptyState({ icon: Icon, title, description, action, className }: EmptyStateProps) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center py-16 px-6 text-center",
        className
      )}
    >
      <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-surface-elevated border border-surface-border mb-5">
        <Icon className="h-7 w-7 text-text-muted" />
      </div>
      <h3 className="text-heading-md text-text-primary mb-1.5">{title}</h3>
      <p className="text-body-md text-text-secondary max-w-sm mb-6">{description}</p>
      {action}
    </div>
  );
}

export { EmptyState };
