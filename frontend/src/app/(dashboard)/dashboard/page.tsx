"use client";

import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  Package,
  AlertTriangle,
  GitCompare,
  Store,
  Clock,
  ArrowRight,
} from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { dashboard, matches, type DashboardStats, type MatchResult } from "@/lib/api";
import { StatCard } from "@/components/ui/stat-card";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { formatRelativeTime } from "@/lib/utils";
import Link from "next/link";

const container = {
  hidden: { opacity: 0 },
  show: {
    opacity: 1,
    transition: { staggerChildren: 0.06 },
  },
};

const fadeUp = {
  hidden: { opacity: 0, y: 12 },
  show: { opacity: 1, y: 0, transition: { duration: 0.35, ease: [0.4, 0, 0.2, 1] as const } },
};

const statusBadge: Record<string, { label: string; variant: "success" | "warning" | "danger" | "default" }> = {
  confirmed: { label: "Confirmed", variant: "danger" },
  pending: { label: "Pending", variant: "warning" },
  reviewed: { label: "Reviewed", variant: "default" },
  dismissed: { label: "Dismissed", variant: "default" },
  auto_dismissed: { label: "Auto-dismissed", variant: "muted" as "default" },
};

export default function DashboardPage() {
  const { token } = useAuth();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [recentMatches, setRecentMatches] = useState<MatchResult[]>([]);
  const [statsLoading, setStatsLoading] = useState(true);
  const [matchesLoading, setMatchesLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token) return;

    async function fetchData() {
      try {
        const [statsResult, matchesResult] = await Promise.all([
          dashboard.stats(token!),
          matches.list(token!),
        ]);
        setStats(statsResult);
        setRecentMatches(matchesResult.slice(0, 5));
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load dashboard data");
      } finally {
        setStatsLoading(false);
        setMatchesLoading(false);
      }
    }

    fetchData();
  }, [token]);

  return (
    <motion.div
      className="space-y-6 lg:space-y-8"
      variants={container}
      initial="hidden"
      animate="show"
    >
      {/* Header */}
      <motion.div variants={fadeUp}>
        <h1 className="text-display-sm text-text-primary">Dashboard</h1>
        <p className="text-body-md text-text-secondary mt-1">
          Overview of your product recall monitoring
        </p>
      </motion.div>

      {/* Error */}
      {error && (
        <motion.div
          variants={fadeUp}
          className="rounded-xl border border-danger/20 bg-danger/5 px-5 py-3 text-sm text-danger"
        >
          {error}
        </motion.div>
      )}

      {/* Stat cards */}
      <motion.div variants={fadeUp} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {statsLoading
          ? Array.from({ length: 4 }).map((_, i) => (
              <div key={i} className="rounded-xl border border-surface-border bg-surface p-5 space-y-3">
                <div className="flex items-center gap-3">
                  <Skeleton className="h-10 w-10 rounded-lg" />
                  <Skeleton className="h-4 w-20" />
                </div>
                <Skeleton className="h-8 w-16" />
              </div>
            ))
          : stats && (
              <>
                <StatCard icon={Package} label="Total Products" value={stats.total_products} accent="default" />
                <StatCard icon={AlertTriangle} label="Active Recalls" value={stats.total_recalls} accent="danger" />
                <StatCard icon={GitCompare} label="Matches Found" value={stats.total_matches} accent="warning" />
                <StatCard icon={Store} label="Stores Connected" value={stats.stores_connected} accent="success" />
              </>
            )}
      </motion.div>

      {/* Recent matches + activity */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 lg:gap-6">
        {/* Recent matches table */}
        <motion.div variants={fadeUp} className="lg:col-span-2">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>Recent Matches</CardTitle>
              <Link
                href="/matches"
                className="flex items-center gap-1 text-xs font-medium text-text-muted hover:text-text-primary transition-colors"
              >
                View all <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </CardHeader>
            <CardContent className="p-0">
              {matchesLoading ? (
                <div className="p-5 space-y-4">
                  {Array.from({ length: 4 }).map((_, i) => (
                    <div key={i} className="flex items-center gap-4">
                      <Skeleton className="h-4 flex-1" />
                      <Skeleton className="h-4 w-24" />
                      <Skeleton className="h-5 w-16 rounded-full" />
                    </div>
                  ))}
                </div>
              ) : recentMatches.length > 0 ? (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-surface-border">
                        <th className="text-left px-5 py-3 text-xs font-medium text-text-muted uppercase tracking-wider">
                          Product
                        </th>
                        <th className="text-left px-5 py-3 text-xs font-medium text-text-muted uppercase tracking-wider">
                          Recall
                        </th>
                        <th className="text-left px-5 py-3 text-xs font-medium text-text-muted uppercase tracking-wider">
                          Confidence
                        </th>
                        <th className="text-left px-5 py-3 text-xs font-medium text-text-muted uppercase tracking-wider">
                          Status
                        </th>
                        <th className="text-left px-5 py-3 text-xs font-medium text-text-muted uppercase tracking-wider">
                          Time
                        </th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-surface-border">
                      {recentMatches.map((match) => {
                        const status = statusBadge[match.status] || statusBadge.pending;
                        return (
                          <tr
                            key={match.id}
                            className="hover:bg-surface-hover/50 transition-colors"
                          >
                            <td className="px-5 py-3.5 text-text-primary font-medium max-w-[200px] truncate">
                              {match.product?.title || match.product_id}
                            </td>
                            <td className="px-5 py-3.5 text-text-secondary max-w-[200px] truncate">
                              {match.recall_record?.title || match.recall_record_id}
                            </td>
                            <td className="px-5 py-3.5">
                              <span className="text-text-primary font-mono font-medium">
                                {Math.round(match.confidence_score * 100)}%
                              </span>
                            </td>
                            <td className="px-5 py-3.5">
                              <Badge variant={status.variant}>{status.label}</Badge>
                            </td>
                            <td className="px-5 py-3.5 text-text-muted text-xs whitespace-nowrap">
                              {formatRelativeTime(match.created_at)}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div className="py-12 text-center text-sm text-text-muted">
                  No matches found yet
                </div>
              )}
            </CardContent>
          </Card>
        </motion.div>

        {/* Recent activity */}
        <motion.div variants={fadeUp}>
          <Card className="h-full">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Clock className="h-4 w-4 text-text-muted" />
                Recent Activity
              </CardTitle>
            </CardHeader>
            <CardContent>
              {statsLoading ? (
                <div className="space-y-4">
                  {Array.from({ length: 5 }).map((_, i) => (
                    <div key={i} className="flex items-start gap-3">
                      <Skeleton className="h-8 w-8 rounded-full shrink-0" />
                      <div className="flex-1 space-y-1.5">
                        <Skeleton className="h-3.5 w-full" />
                        <Skeleton className="h-3 w-16" />
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="space-y-0.5">
                  {[
                    { text: "Dashboard loaded", time: "just now", color: "bg-white/10" },
                    { text: "System initialized", time: "just now", color: "bg-white/10" },
                    { text: "Ready to monitor", time: "just now", color: "bg-success/10" },
                  ].map((item, i) => (
                    <div key={i} className="flex items-start gap-3 py-3">
                      <div className={`mt-0.5 h-8 w-8 rounded-full ${item.color} flex items-center justify-center shrink-0`}>
                        <Clock className="h-3.5 w-3.5 text-text-muted" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="text-sm text-text-secondary">{item.text}</p>
                        <p className="text-xs text-text-muted mt-0.5">{item.time}</p>
                      </div>
                    </div>
                  ))}
                  <div className="pt-4 text-center">
                    <p className="text-xs text-text-muted">
                      {stats?.last_scan_at
                        ? `Last scan: ${formatRelativeTime(stats.last_scan_at)}`
                        : "No scans yet"}
                    </p>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </motion.div>
      </div>
    </motion.div>
  );
}
