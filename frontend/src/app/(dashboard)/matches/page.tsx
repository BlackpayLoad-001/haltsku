"use client";

import { useState, useEffect, useMemo, useCallback } from "react";
import { motion, type Variants } from "framer-motion";
import {
  Search,
  GitCompare,
  Check,
  X,
  Package,
  AlertTriangle,
  ChevronDown,
  XCircle,
} from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { matches as matchesApi, type MatchResult } from "@/lib/api";
import { formatNumber } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { EmptyState } from "@/components/ui/empty-state";
import {
  Table,
  TableHeader,
  TableBody,
  TableRow,
  TableHead,
  TableCell,
} from "@/components/ui/table";

const stagger: Variants = {
  hidden: { opacity: 0 },
  show: {
    opacity: 1,
    transition: { staggerChildren: 0.04 },
  },
};

const fadeUp: Variants = {
  hidden: { opacity: 0, y: 8 },
  show: { opacity: 1, y: 0, transition: { duration: 0.3, ease: [0.4, 0, 0.2, 1] } },
};

function confidenceColor(score: number) {
  if (score >= 90) return { text: "text-success", bg: "bg-success/10", border: "border-success/20" };
  if (score >= 75) return { text: "text-warning", bg: "bg-warning/10", border: "border-warning/20" };
  return { text: "text-text-muted", bg: "bg-surface-elevated", border: "border-surface-border" };
}

const statusVariant: Record<string, "warning" | "success" | "muted"> = {
  pending: "warning",
  confirmed: "success",
  dismissed: "muted",
};

const stageLabels: Record<string, string> = {
  exact_identifier: "Exact ID",
  fuzzy_text: "Fuzzy Text",
  partial_match: "Partial",
  manual: "Manual",
};

export default function MatchesPage() {
  const { token } = useAuth();
  const [allMatches, setAllMatches] = useState<MatchResult[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actingId, setActingId] = useState<string | null>(null);

  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [confidenceFilter, setConfidenceFilter] = useState("");
  const [page, setPage] = useState(1);

  const fetchMatches = useCallback(async () => {
    if (!token) return;
    setIsLoading(true);
    setError(null);
    try {
      const data = await matchesApi.list(token);
      setAllMatches(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load matches");
    } finally {
      setIsLoading(false);
    }
  }, [token]);

  useEffect(() => {
    fetchMatches();
  }, [fetchMatches]);

  const filtered = useMemo(() => {
    let result = allMatches;
    if (search) {
      const q = search.toLowerCase();
      result = result.filter(
        (m) =>
          (m.product?.title && m.product.title.toLowerCase().includes(q)) ||
          (m.recall_record?.title && m.recall_record.title.toLowerCase().includes(q))
      );
    }
    if (statusFilter) {
      result = result.filter((m) => m.status === statusFilter);
    }
    if (confidenceFilter) {
      const min = parseInt(confidenceFilter, 10);
      result = result.filter((m) => m.confidence_score >= min);
    }
    return result;
  }, [allMatches, search, statusFilter, confidenceFilter]);

  const totalPages = Math.ceil(filtered.length / 15);
  const paginated = filtered.slice((page - 1) * 15, page * 15);

  useEffect(() => {
    setPage(1);
  }, [search, statusFilter, confidenceFilter]);

  async function handleAction(matchId: string, action: "confirm" | "dismiss") {
    if (!token) return;
    setActingId(matchId);
    try {
      await matchesApi.action(token, matchId, { action });
      setAllMatches((prev) =>
        prev.map((m) =>
          m.id === matchId
            ? { ...m, status: action === "confirm" ? "confirmed" : "dismissed" }
            : m
        )
      );
    } catch (err) {
      console.error("Match action failed:", err);
    } finally {
      setActingId(null);
    }
  }

  return (
    <motion.div
      className="space-y-6"
      variants={stagger}
      initial="hidden"
      animate="show"
    >
      <motion.div variants={fadeUp} className="flex items-center justify-between">
        <div>
          <h1 className="text-display-md text-text-primary">Matches</h1>
          <p className="text-body-md text-text-muted mt-1">
            {isLoading ? (
              <Skeleton className="h-4 w-48" />
            ) : (
              `${formatNumber(filtered.length)} match${filtered.length !== 1 ? "es" : ""} found`
            )}
          </p>
        </div>
      </motion.div>

      <motion.div variants={fadeUp} className="flex flex-col sm:flex-row gap-3">
        <div className="flex-1">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-text-muted pointer-events-none" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by product or recall name..."
              className="flex h-10 w-full rounded-lg border border-surface-border bg-surface pl-10 pr-3 py-2 text-body-md text-text-primary placeholder:text-text-muted transition-colors duration-200 focus:border-white/20 focus:outline-none focus:ring-2 focus:ring-white/10"
            />
            {search && (
              <button
                onClick={() => setSearch("")}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-text-muted hover:text-text-primary"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            )}
          </div>
        </div>
        <div className="flex gap-3">
          <div className="relative">
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="h-10 rounded-lg border border-surface-border bg-surface px-3 pr-8 text-body-md text-text-primary appearance-none focus:border-white/20 focus:outline-none focus:ring-2 focus:ring-white/10"
            >
              <option value="">All Status</option>
              <option value="pending">Pending</option>
              <option value="confirmed">Confirmed</option>
              <option value="dismissed">Dismissed</option>
            </select>
            <ChevronDown className="absolute right-2.5 top-1/2 -translate-y-1/2 h-4 w-4 text-text-muted pointer-events-none" />
          </div>
          <div className="relative">
            <select
              value={confidenceFilter}
              onChange={(e) => setConfidenceFilter(e.target.value)}
              className="h-10 rounded-lg border border-surface-border bg-surface px-3 pr-8 text-body-md text-text-primary appearance-none focus:border-white/20 focus:outline-none focus:ring-2 focus:ring-white/10"
            >
              <option value="">All Confidence</option>
              <option value="90">90% or higher</option>
              <option value="75">75% or higher</option>
              <option value="50">50% or higher</option>
            </select>
            <ChevronDown className="absolute right-2.5 top-1/2 -translate-y-1/2 h-4 w-4 text-text-muted pointer-events-none" />
          </div>
        </div>
      </motion.div>

      <motion.div variants={fadeUp}>
        <Card className="overflow-hidden">
          {isLoading ? (
            <div className="p-5 space-y-4">
              {Array.from({ length: 5 }).map((_, i) => (
                <div key={i} className="flex items-center gap-4">
                  <Skeleton className="h-4 flex-1" />
                  <Skeleton className="h-4 flex-1" />
                  <Skeleton className="h-6 w-14 rounded-full" />
                  <Skeleton className="h-6 w-16 rounded-full" />
                </div>
              ))}
            </div>
          ) : error ? (
            <EmptyState
              icon={XCircle}
              title="Failed to load matches"
              description={error}
              action={
                <Button variant="secondary" onClick={fetchMatches}>
                  Retry
                </Button>
              }
            />
          ) : filtered.length === 0 ? (
            <EmptyState
              icon={GitCompare}
              title="No matches found"
              description="Products will be checked against recalls automatically."
            />
          ) : (
            <>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Product</TableHead>
                    <TableHead>Recall</TableHead>
                    <TableHead>Confidence %</TableHead>
                    <TableHead>Stage</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {paginated.map((match) => {
                    const pct = Math.round(match.confidence_score);
                    const colors = confidenceColor(pct);
                    const isActing = actingId === match.id;
                    const isResolved = match.status !== "pending";

                    return (
                      <TableRow key={match.id}>
                        <TableCell>
                          <div className="flex items-center gap-2 min-w-0">
                            <Package className="h-4 w-4 text-text-muted shrink-0" />
                            <span className="text-body-md text-text-primary font-medium truncate max-w-[200px]">
                              {match.product?.title || "Unknown Product"}
                            </span>
                          </div>
                        </TableCell>
                        <TableCell>
                          <div className="flex items-center gap-2 min-w-0">
                            <AlertTriangle className="h-4 w-4 text-danger/60 shrink-0" />
                            <span className="text-body-md text-text-secondary truncate max-w-[200px]">
                              {match.recall_record?.title || "Unknown Recall"}
                            </span>
                          </div>
                        </TableCell>
                        <TableCell>
                          <span
                            className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-caption font-semibold ${colors.bg} ${colors.text} border ${colors.border}`}
                          >
                            {pct}%
                          </span>
                        </TableCell>
                        <TableCell>
                          <Badge variant="default">
                            {stageLabels[match.matching_stage] || match.matching_stage}
                          </Badge>
                        </TableCell>
                        <TableCell>
                          <Badge variant={statusVariant[match.status] || "default"}>
                            {match.status.charAt(0).toUpperCase() + match.status.slice(1)}
                          </Badge>
                        </TableCell>
                        <TableCell className="text-right">
                          {!isResolved ? (
                            <div className="flex items-center justify-end gap-1">
                              <Button
                                variant="ghost"
                                size="sm"
                                className="text-success"
                                onClick={() => handleAction(match.id, "confirm")}
                                disabled={isActing}
                              >
                                <Check className="h-3.5 w-3.5" />
                                Confirm
                              </Button>
                              <Button
                                variant="ghost"
                                size="sm"
                                className="text-danger"
                                onClick={() => handleAction(match.id, "dismiss")}
                                disabled={isActing}
                              >
                                <X className="h-3.5 w-3.5" />
                                Dismiss
                              </Button>
                            </div>
                          ) : (
                            <span className="text-caption text-text-muted">
                              {match.status === "confirmed" ? "Confirmed" : "Dismissed"}
                            </span>
                          )}
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>

              {totalPages > 1 && (
                <div className="flex items-center justify-between px-4 py-3 border-t border-surface-border">
                  <p className="text-body-sm text-text-muted">
                    Showing {(page - 1) * 15 + 1} to{" "}
                    {Math.min(page * 15, filtered.length)} of{" "}
                    {formatNumber(filtered.length)}
                  </p>
                  <div className="flex items-center gap-1">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => setPage((p) => Math.max(1, p - 1))}
                      disabled={page <= 1}
                    >
                      Previous
                    </Button>
                    {Array.from({ length: Math.min(totalPages, 5) }, (_, i) => {
                      let pageNum: number;
                      if (totalPages <= 5) {
                        pageNum = i + 1;
                      } else if (page <= 3) {
                        pageNum = i + 1;
                      } else if (page >= totalPages - 2) {
                        pageNum = totalPages - 4 + i;
                      } else {
                        pageNum = page - 2 + i;
                      }
                      return (
                        <Button
                          key={pageNum}
                          variant={pageNum === page ? "primary" : "ghost"}
                          size="sm"
                          onClick={() => setPage(pageNum)}
                          className="w-9 h-9 p-0"
                        >
                          {pageNum}
                        </Button>
                      );
                    })}
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                      disabled={page >= totalPages}
                    >
                      Next
                    </Button>
                  </div>
                </div>
              )}
            </>
          )}
        </Card>
      </motion.div>
    </motion.div>
  );
}
