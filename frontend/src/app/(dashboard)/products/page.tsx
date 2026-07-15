"use client";

import { useState, useEffect, useMemo } from "react";
import { motion, type Variants } from "framer-motion";
import {
  Search,
  Package,
  AlertCircle,
  ChevronDown,
  X,
} from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { products, stores, type Product, type Store as StoreType } from "@/lib/api";
import { formatNumber, truncate } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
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
import ProductDetailModal from "@/components/product-detail-modal";

const PAGE_SIZE = 15;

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

export default function ProductsPage() {
  const { token } = useAuth();
  const [allProducts, setAllProducts] = useState<Product[]>([]);
  const [allStores, setAllStores] = useState<StoreType[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState("");
  const [storeFilter, setStoreFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [page, setPage] = useState(1);
  const [expandedRow, setExpandedRow] = useState<string | null>(null);
  const [selectedProduct, setSelectedProduct] = useState<Product | null>(null);
  const [showModal, setShowModal] = useState(false);

  useEffect(() => {
    if (!token) return;
    async function load() {
      setIsLoading(true);
      setError(null);
      try {
        const [prods, str] = await Promise.all([
          products.list(token!),
          stores.list(token!),
        ]);
        setAllProducts(prods);
        setAllStores(str);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load products");
      } finally {
        setIsLoading(false);
      }
    }
    load();
  }, [token]);

  const filtered = useMemo(() => {
    let result = allProducts;
    if (search) {
      const q = search.toLowerCase();
      result = result.filter(
        (p) =>
          p.title.toLowerCase().includes(q) ||
          (p.vendor && p.vendor.toLowerCase().includes(q)) ||
          (p.upc && p.upc.includes(q))
      );
    }
    if (storeFilter) {
      result = result.filter((p) => p.store_id === storeFilter);
    }
    if (statusFilter) {
      result = result.filter((p) => p.status === statusFilter);
    }
    return result;
  }, [allProducts, search, storeFilter, statusFilter]);

  const totalPages = Math.ceil(filtered.length / PAGE_SIZE);
  const paginated = filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  useEffect(() => {
    setPage(1);
  }, [search, storeFilter, statusFilter]);

  function handleRowClick(product: Product) {
    if (expandedRow === product.id) {
      setExpandedRow(null);
    } else {
      setExpandedRow(product.id);
    }
  }

  function handleViewDetails(product: Product) {
    setSelectedProduct(product);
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
          <h1 className="text-display-md text-text-primary">Products</h1>
          <p className="text-body-md text-text-muted mt-1">
            {isLoading ? (
              <Skeleton className="h-4 w-48" />
            ) : (
              `${formatNumber(filtered.length)} product${filtered.length !== 1 ? "s" : ""} tracked`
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
              placeholder="Search products by title, vendor, or UPC..."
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
              value={storeFilter}
              onChange={(e) => setStoreFilter(e.target.value)}
              className="h-10 rounded-lg border border-surface-border bg-surface px-3 pr-8 text-body-md text-text-primary appearance-none focus:border-white/20 focus:outline-none focus:ring-2 focus:ring-white/10"
            >
              <option value="">All Stores</option>
              {allStores.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.store_name}
                </option>
              ))}
            </select>
            <ChevronDown className="absolute right-2.5 top-1/2 -translate-y-1/2 h-4 w-4 text-text-muted pointer-events-none" />
          </div>
          <div className="relative">
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="h-10 rounded-lg border border-surface-border bg-surface px-3 pr-8 text-body-md text-text-primary appearance-none focus:border-white/20 focus:outline-none focus:ring-2 focus:ring-white/10"
            >
              <option value="">All Status</option>
              <option value="active">Active</option>
              <option value="draft">Draft</option>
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
                  <Skeleton className="h-10 w-10 rounded-lg shrink-0" />
                  <div className="flex-1 space-y-2">
                    <Skeleton className="h-4 w-48" />
                    <Skeleton className="h-3 w-24" />
                  </div>
                  <Skeleton className="h-6 w-16 rounded-full" />
                  <Skeleton className="h-6 w-12 rounded-full" />
                </div>
              ))}
            </div>
          ) : error ? (
            <EmptyState
              icon={AlertCircle}
              title="Failed to load products"
              description={error}
              action={
                <Button variant="secondary" onClick={() => window.location.reload()}>
                  Retry
                </Button>
              }
            />
          ) : filtered.length === 0 ? (
            <EmptyState
              icon={Package}
              title="No products yet"
              description="Connect a store to sync products."
              action={
                <Button variant="primary" onClick={() => (window.location.href = "/stores")}>
                  Connect a Store
                </Button>
              }
            />
          ) : (
            <>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Product Title</TableHead>
                    <TableHead>Vendor</TableHead>
                    <TableHead>Type</TableHead>
                    <TableHead>UPC</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Recalled?</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {paginated.map((product) => (
                    <>
                      <TableRow
                        key={product.id}
                        onClick={() => handleRowClick(product)}
                        className="cursor-pointer"
                      >
                        <TableCell>
                          <div className="flex items-center gap-3">
                            <div className="h-9 w-9 rounded-lg bg-surface-hover flex items-center justify-center shrink-0">
                              <Package className="h-4 w-4 text-text-muted" />
                            </div>
                            <div className="min-w-0">
                              <p className="text-body-md text-text-primary font-medium truncate max-w-[240px]">
                                {product.title}
                              </p>
                              <p className="text-caption text-text-muted">
                                {truncate(product.id, 8)}
                              </p>
                            </div>
                          </div>
                        </TableCell>
                        <TableCell>
                          <span className="text-body-md text-text-secondary">
                            {product.vendor || <span className="text-text-muted italic">—</span>}
                          </span>
                        </TableCell>
                        <TableCell>
                          <span className="text-body-md text-text-secondary">
                            {product.product_type || <span className="text-text-muted italic">—</span>}
                          </span>
                        </TableCell>
                        <TableCell>
                          <span className="text-body-sm font-mono text-text-secondary">
                            {product.upc || <span className="text-text-muted italic">—</span>}
                          </span>
                        </TableCell>
                        <TableCell>
                          <Badge variant={product.status === "active" ? "success" : "muted"}>
                            {product.status === "active" ? "Active" : "Draft"}
                          </Badge>
                        </TableCell>
                        <TableCell>
                          {product.is_recalled ? (
                            <Badge variant="danger">Yes</Badge>
                          ) : (
                            <span className="text-body-sm text-text-muted">No</span>
                          )}
                        </TableCell>
                      </TableRow>
                      {expandedRow === product.id && (
                        <TableRow key={`${product.id}-expanded`}>
                          <TableCell colSpan={6} className="!p-0">
                            <motion.div
                              initial={{ height: 0, opacity: 0 }}
                              animate={{ height: "auto", opacity: 1 }}
                              transition={{ duration: 0.2 }}
                              className="border-t border-surface-border bg-bg-muted"
                            >
                              <div className="px-6 py-4 flex items-center justify-between">
                                <div className="flex items-center gap-6">
                                  <div>
                                    <p className="text-caption text-text-muted uppercase tracking-wider mb-1">
                                      GTIN
                                    </p>
                                    <p className="text-body-md font-mono text-text-primary">
                                      {product.gtin || "—"}
                                    </p>
                                  </div>
                                  <div>
                                    <p className="text-caption text-text-muted uppercase tracking-wider mb-1">
                                      Store
                                    </p>
                                    <p className="text-body-md text-text-primary">
                                      {allStores.find((s) => s.id === product.store_id)?.store_name || "—"}
                                    </p>
                                  </div>
                                </div>
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    handleViewDetails(product);
                                  }}
                                >
                                  View Full Details
                                </Button>
                              </div>
                            </motion.div>
                          </TableCell>
                        </TableRow>
                      )}
                    </>
                  ))}
                </TableBody>
              </Table>

              {totalPages > 1 && (
                <div className="flex items-center justify-between px-4 py-3 border-t border-surface-border">
                  <p className="text-body-sm text-text-muted">
                    Showing {(page - 1) * PAGE_SIZE + 1} to{" "}
                    {Math.min(page * PAGE_SIZE, filtered.length)} of{" "}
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

      <ProductDetailModal
        product={selectedProduct}
        isOpen={showModal}
        onClose={() => {
          setShowModal(false);
          setSelectedProduct(null);
        }}
      />
    </motion.div>
  );
}
