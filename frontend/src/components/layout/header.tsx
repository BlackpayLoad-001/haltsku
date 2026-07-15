"use client";

import { type ReactNode } from "react";
import { ChevronRight } from "lucide-react";
import { cn } from "@/lib/utils";

interface Breadcrumb {
  label: string;
  href?: string;
}

interface HeaderProps {
  title: string;
  breadcrumbs?: Breadcrumb[];
  actions?: ReactNode;
  className?: string;
}

export default function Header({
  title,
  breadcrumbs,
  actions,
  className,
}: HeaderProps) {
  return (
    <header
      className={cn(
        "flex flex-col gap-4 px-6 py-5 border-b border-white/[0.08] bg-bg",
        className
      )}
    >
      <div className="flex items-center justify-between">
        <div className="flex flex-col gap-1">
          {breadcrumbs && breadcrumbs.length > 0 && (
            <nav className="flex items-center gap-1.5 text-sm text-text-muted">
              {breadcrumbs.map((crumb, i) => (
                <span key={i} className="flex items-center gap-1.5">
                  {i > 0 && (
                    <ChevronRight className="h-3 w-3 text-text-muted/50" />
                  )}
                  {crumb.href ? (
                    <a
                      href={crumb.href}
                      className="hover:text-text-secondary transition-colors"
                    >
                      {crumb.label}
                    </a>
                  ) : (
                    <span className="text-text-secondary">{crumb.label}</span>
                  )}
                </span>
              ))}
            </nav>
          )}
          <h1 className="text-display-sm text-white">{title}</h1>
        </div>
        {actions && <div className="flex items-center gap-3">{actions}</div>}
      </div>
    </header>
  );
}
