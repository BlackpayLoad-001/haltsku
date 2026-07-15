"use client";

import { Package, Tag, Hash, Calendar } from "lucide-react";
import {
  Modal,
  ModalContent,
  ModalHeader,
  ModalTitle,
  ModalFooter,
  ModalClose,
} from "@/components/ui/modal";
import { Badge } from "@/components/ui/badge";
import { formatDate } from "@/lib/utils";
import type { Product } from "@/lib/api";

interface ProductDetailModalProps {
  product: Product | null;
  isOpen: boolean;
  onClose: () => void;
}

export default function ProductDetailModal({
  product,
  isOpen,
  onClose,
}: ProductDetailModalProps) {
  return (
    <Modal open={isOpen} onOpenChange={(open) => !open && onClose()}>
      <ModalContent className="max-w-lg">
        {product && (
          <>
            <ModalHeader>
              <ModalTitle>Product Details</ModalTitle>
            </ModalHeader>

            <div className="space-y-6">
              <div>
                <h3 className="text-display-sm text-text-primary mb-1">
                  {product.title}
                </h3>
                <div className="flex items-center gap-3 mt-3">
                  <Badge variant={product.status === "active" ? "success" : "muted"}>
                    {product.status === "active" ? "Active" : "Draft"}
                  </Badge>
                  {product.is_recalled && (
                    <Badge variant="danger">Recalled</Badge>
                  )}
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div className="rounded-lg bg-bg-muted border border-surface-border p-3">
                  <div className="flex items-center gap-1.5 mb-1">
                    <Hash className="h-3 w-3 text-text-muted" />
                    <span className="text-caption text-text-muted font-medium uppercase tracking-wider">
                      UPC
                    </span>
                  </div>
                  <p className="text-body-md text-text-primary font-mono">
                    {product.upc || <span className="text-text-muted italic">Not set</span>}
                  </p>
                </div>
                <div className="rounded-lg bg-bg-muted border border-surface-border p-3">
                  <div className="flex items-center gap-1.5 mb-1">
                    <Hash className="h-3 w-3 text-text-muted" />
                    <span className="text-caption text-text-muted font-medium uppercase tracking-wider">
                      GTIN
                    </span>
                  </div>
                  <p className="text-body-md text-text-primary font-mono">
                    {product.gtin || <span className="text-text-muted italic">Not set</span>}
                  </p>
                </div>
              </div>

              <div className="space-y-3">
                <div className="flex items-center justify-between py-2 border-b border-surface-border">
                  <span className="text-body-sm text-text-muted flex items-center gap-2">
                    <Package className="h-4 w-4" />
                    Vendor
                  </span>
                  <span className="text-body-sm text-text-primary font-medium">
                    {product.vendor || <span className="text-text-muted italic">—</span>}
                  </span>
                </div>
                <div className="flex items-center justify-between py-2 border-b border-surface-border">
                  <span className="text-body-sm text-text-muted flex items-center gap-2">
                    <Tag className="h-4 w-4" />
                    Product Type
                  </span>
                  <span className="text-body-sm text-text-primary font-medium">
                    {product.product_type || <span className="text-text-muted italic">—</span>}
                  </span>
                </div>
                <div className="flex items-center justify-between py-2 border-b border-surface-border">
                  <span className="text-body-sm text-text-muted flex items-center gap-2">
                    <Calendar className="h-4 w-4" />
                    Created
                  </span>
                  <span className="text-body-sm text-text-primary">
                    {formatDate(product.created_at)}
                  </span>
                </div>
              </div>
            </div>

            <ModalFooter>
              <ModalClose className="inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-lg text-sm font-medium transition-all duration-200 h-9 px-4 text-text-secondary bg-surface border border-surface-border hover:bg-surface-hover hover:text-text-primary">
                Close
              </ModalClose>
            </ModalFooter>
          </>
        )}
      </ModalContent>
    </Modal>
  );
}
