"use client";

import { cn } from "@/lib/utils";
import { type LucideIcon } from "lucide-react";

export interface TabItem {
  key: string;
  label: string;
  icon: LucideIcon;
}

interface SettingsTabNavProps {
  tabs: TabItem[];
  activeTab: string;
  onTabChange: (key: string) => void;
}

export default function SettingsTabNav({
  tabs,
  activeTab,
  onTabChange,
}: SettingsTabNavProps) {
  return (
    <div className="flex gap-1 p-1 bg-surface rounded-xl border border-surface-border w-fit">
      {tabs.map((tab) => {
        const isActive = activeTab === tab.key;
        return (
          <button
            key={tab.key}
            onClick={() => onTabChange(tab.key)}
            className={cn(
              "flex items-center gap-2 px-4 py-2 text-body-sm font-medium rounded-lg transition-all duration-200",
              isActive
                ? "bg-white text-black shadow-sm"
                : "text-text-secondary hover:text-text-primary hover:bg-surface-hover"
            )}
          >
            <tab.icon className="h-4 w-4" />
            {tab.label}
          </button>
        );
      })}
    </div>
  );
}
