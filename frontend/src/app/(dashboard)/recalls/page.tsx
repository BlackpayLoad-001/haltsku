"use client";

import { useState, useEffect, useMemo } from "react";
import { motion, type Variants } from "framer-motion";
import {
  Search,
  AlertTriangle,
  ChevronDown,
  X,
} from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { recalls, type RecallRecord } from "@/lib/api";
import { formatNumber, formatDate, truncate } from "@/lib/utils";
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
import RecallDetailModal from "@/components/recall-detail-modal";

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

const riskVariant: Record<string, "danger" | "warning" | "default" | "muted"> = {
  critical: "danger",
  high: "warning",
  medium: "default",
  low: "muted",
};

export default function RecallsPage() {
  const { token } = useAuth();
  const [allRecalls, setAllRecalls] = useState<RecallRecord[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState("");
  const [riskFilter, setRiskFilter] = useState("");
  const [sourceFilter, setSourceFilter] = useState("");
  const [page, setPage] = useState(1);
  const [selectedRecall, setSelectedRecall] = useState<RecallRecord | null>(null);
  const [showModal, setShowModal] = useState(false);

  useEffect(() => {
    if (!token) return;
    async function load() {
      setIsLoading(true);
      setError(null);
      try {
        const data = await recalls.list(token!);
        setAllRecalls(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load recalls");
      } finally {
        setIsLoading(false);
      }
    }
    load();
  }, [token]);

  const sources = useMemo(() => {
    const set = new Set<string>();
    allRecalls.forEach((r) => {
      if (r.source_url) {
        try {
          const host = new URL(r.source_url).hostname.replace("www.", "");
          set.add(host);
        } catch {
          // ignore invalid URLs
        }
      }
    });
    return Array.from(set).sort();
  }, [allRecalls]);

  const filtered = useMemo(() => {
    let result = allRecalls;
    if (search) {
      const q = search.toLowerCase();
      result = result.filter(
        (r) =>
          r.title.toLowerCase().includes(q) ||
          r.recall_number.toLowerCase().includes(q) ||
          (r.brand && r.brand.toLowerCase().includes(q)) ||
          (r.manufacturer && r.manufacturer.toLowerCase().includes(q))
      );
    }
    if (riskFilter) {
      result = result.filter((r) => r.risk_level === riskFilter);
    }
    if (sourceFilter) {
      result = result.filter((r) => {
        if (!r.source_url) return false;
        try {
          const host = new URL(r.source_url).hostname.replace("www.", "");
          return host === sourceFilter;
        } catch {
          return false;
        }
      });
    }
    return result;
  }, [allRecalls, search, riskFilter, sourceFilter]);

  const totalPages = Math.ceil(filtered.length / 15);
  const paginated = filtered.slice((page - 1) * 15, page * 15);

  useEffect(() => {
    setPage(1);
  }, [search, riskFilter, sourceFilter]);

  function handleRowClick(recall: RecallRecord) {
    setSelectedRecall(recall);
    setShowModal(true);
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
          <h1 className="text-display-md text-text-primary">Recalls</h1>
          <p className="text-body-md text-text-muted mt-1">
            {isLoading ? (
              <Skeleton className="h-4 w-48" />
            ) : (
              `${formatNumber(filtered.length)} recall${filtered.length !== 1 ? "s" : ""} tracked`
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
              placeholder="Search recalls by title, number, brand..."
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
              value={riskFilter}
              onChange={(e) => setRiskFilter(e.target.value)}
              className="h-10 rounded-lg border border-surface-border bg-surface px-3 pr-8 text-body-md text-text-primary appearance-none focus:border-white/20 focus:outline-none focus:ring-2 focus:ring-white/10"
            >
              <option value="">All Risk Levels</option>
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>
            <ChevronDown className="absolute right-2.5 top-1/2 -translate-y-1/2 h-4 w-4 text-text-muted pointer-events-none" />
          </div>
          <div className="relative">
            <select
              value={sourceFilter}
              onChange={(e) => setSourceFilter(e.target.value)}
              className="h-10 rounded-lg border border-surface-border bg-surface px-3 pr-8 text-body-md text-text-primary appearance-none focus:border-white/20 focus:outline-none focus:ring-2 focus:ring-white/10"
            >
              <option value="">All Sources</option>
              {sources.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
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
                  <Skeleton className="h-4 w-24" />
                  <Skeleton className="h-4 flex-1" />
                  <Skeleton className="h-4 w-20" />
                  <Skeleton className="h-6 w-16 rounded-full" />
                </div>
              ))}
            </div>
          ) : error ? (
            <EmptyState
              icon={AlertTriangle}
              title="Failed to load recalls"
              description={error}
              action={
                <Button variant="secondary" onClick={() => window.location.reload()}>
                  Retry
                </Button>
              }
            />
          ) : filtered.length === 0 ? (
            <EmptyState
              icon={AlertTriangle}
              title="No recalls found"
              description="No recalls match your current filters."
            />
          ) : (
            <>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Recall #</TableHead>
                    <TableHead>Title</TableHead>
                    <TableHead>Brand</TableHead>
                    <TableHead>Manufacturer</TableHead>
                    <TableHead>Hazard</TableHead>
                    <TableHead>Risk Level</TableHead>
                    <TableHead>Date</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {paginated.map((recall) => (
                    <TableRow
                      key={recall.id}
                      onClick={() => handleRowClick(recall)}
                      className="cursor-pointer"
                    >
                      <TableCell>
                        <span className="text-body-sm font-mono text-text-secondary">
                          {truncate(recall.recall_number, 16)}
                        </span>
                      </TableCell>
                      <TableCell>
                        <div className="min-w-0">
                          <p className="text-body-md text-text-primary font-medium truncate max-w-[280px]">
                            {recall.title}
                          </p>
                        </div>
                      </TableCell>
                      <TableCell>
                        <span className="text-body-md text-text-secondary">
                          {recall.brand || <span className="text-text-muted italic">—</span>}
                        </span>
                      </TableCell>
                      <TableCell>
                        <span className="text-body-md text-text-secondary">
                          {recall.manufacturer || <span className="text-text-muted italic">—</span>}
                        </span>
                      </TableCell>
                      <TableCell>
                        <span className="text-body-md text-text-secondary truncate max-w-[160px] block">
                          {recall.hazard || <span className="text-text-muted italic">—</span>}
                        </span>
                      </TableCell>
                      <TableCell>
                        <Badge variant={riskVariant[recall.risk_level] || "default"}>
                          {recall.risk_level.charAt(0).toUpperCase() + recall.risk_level.slice(1)}
                        </Badge>
                      </TableCell>
                      <TableCell>
                        <span className="text-body-sm text-text-muted">
                          {formatDate(recall.created_at)}
                        </span>
                      </TableCell>
                    </TableRow>
                  ))}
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

      <RecallDetailModal
        recall={selectedRecall}
        isOpen={showModal}
        onClose={() => {
          setShowModal(false);
          setSelectedRecall(null);
        }}
      />
    </motion.div>
  );
}
