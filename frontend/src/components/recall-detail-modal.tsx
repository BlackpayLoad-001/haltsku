"use client";

import {
  AlertTriangle,
  Hash,
  Building2,
  Shield,
  ExternalLink,
  Calendar,
  Link2,
} from "lucide-react";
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
import type { RecallRecord } from "@/lib/api";

interface RecallDetailModalProps {
  recall: RecallRecord | null;
  isOpen: boolean;
  onClose: () => void;
}

const riskVariant: Record<string, "danger" | "warning" | "default" | "muted"> = {
  critical: "danger",
  high: "warning",
  medium: "default",
  low: "muted",
};

export default function RecallDetailModal({
  recall,
  isOpen,
  onClose,
}: RecallDetailModalProps) {
  return (
    <Modal open={isOpen} onOpenChange={(open) => !open && onClose()}>
      <ModalContent className="max-w-2xl">
        {recall && (
          <>
            <ModalHeader>
              <ModalTitle>Recall Details</ModalTitle>
            </ModalHeader>

            <div className="space-y-6">
              <div>
                <div className="flex items-start gap-3 mb-3">
                  <div className="p-2 rounded-lg bg-danger/10 shrink-0">
                    <AlertTriangle className="h-5 w-5 text-danger" />
                  </div>
                  <div className="min-w-0 flex-1">
                    <h3 className="text-heading-lg text-text-primary">
                      {recall.title}
                    </h3>
                    <p className="text-body-sm text-text-muted mt-1 font-mono">
                      {recall.recall_number}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-2 mt-3">
                  <Badge variant={riskVariant[recall.risk_level] || "default"}>
                    {recall.risk_level.charAt(0).toUpperCase() + recall.risk_level.slice(1)} Risk
                  </Badge>
                </div>
              </div>

              {recall.description && (
                <div className="rounded-lg bg-bg-muted border border-surface-border p-4">
                  <p className="text-body-md text-text-secondary leading-relaxed whitespace-pre-line">
                    {recall.description}
                  </p>
                </div>
              )}

              <div className="space-y-3">
                <div className="flex items-center justify-between py-2 border-b border-surface-border">
                  <span className="text-body-sm text-text-muted flex items-center gap-2">
                    <Building2 className="h-4 w-4" />
                    Brand
                  </span>
                  <span className="text-body-sm text-text-primary font-medium">
                    {recall.brand || <span className="text-text-muted italic">—</span>}
                  </span>
                </div>
                <div className="flex items-center justify-between py-2 border-b border-surface-border">
                  <span className="text-body-sm text-text-muted flex items-center gap-2">
                    <Building2 className="h-4 w-4" />
                    Manufacturer
                  </span>
                  <span className="text-body-sm text-text-primary font-medium">
                    {recall.manufacturer || <span className="text-text-muted italic">—</span>}
                  </span>
                </div>
                <div className="flex items-center justify-between py-2 border-b border-surface-border">
                  <span className="text-body-sm text-text-muted flex items-center gap-2">
                    <Shield className="h-4 w-4" />
                    Hazard
                  </span>
                  <span className="text-body-sm text-text-primary font-medium">
                    {recall.hazard || <span className="text-text-muted italic">—</span>}
                  </span>
                </div>
                <div className="flex items-center justify-between py-2 border-b border-surface-border">
                  <span className="text-body-sm text-text-muted flex items-center gap-2">
                    <Calendar className="h-4 w-4" />
                    Created
                  </span>
                  <span className="text-body-sm text-text-primary">
                    {formatDate(recall.created_at)}
                  </span>
                </div>
              </div>

              {recall.upc_codes && recall.upc_codes.length > 0 && (
                <div>
                  <h4 className="text-body-sm font-medium text-text-secondary mb-2 flex items-center gap-2">
                    <Hash className="h-4 w-4" />
                    UPC/GTIN Codes
                  </h4>
                  <div className="flex flex-wrap gap-2">
                    {recall.upc_codes.map((code, i) => (
                      <span
                        key={i}
                        className="inline-flex items-center rounded-lg bg-accent-muted border border-surface-border px-2.5 py-1 text-body-sm font-mono text-text-secondary"
                      >
                        {code}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {recall.source_url && (
                <a
                  href={recall.source_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 text-body-sm text-accent hover:underline transition-colors"
                >
                  <Link2 className="h-4 w-4" />
                  View Source
                  <ExternalLink className="h-3 w-3" />
                </a>
              )}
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
