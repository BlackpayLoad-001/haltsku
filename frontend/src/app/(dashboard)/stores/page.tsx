"use client";

import { useEffect, useState, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Store,
  Plus,
  Package,
  ExternalLink,
  Unplug,
  Info,
  Loader2,
} from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { stores, type Store as StoreType } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { EmptyState } from "@/components/ui/empty-state";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Modal,
  ModalContent,
  ModalHeader,
  ModalTitle,
  ModalFooter,
} from "@/components/ui/modal";
import { formatRelativeTime } from "@/lib/utils";

const container = {
  hidden: { opacity: 0 },
  show: {
    opacity: 1,
    transition: { staggerChildren: 0.08 },
  },
};

const fadeUp = {
  hidden: { opacity: 0, y: 12 },
  show: { opacity: 1, y: 0, transition: { duration: 0.35, ease: [0.4, 0, 0.2, 1] as const } },
};

export default function StoresPage() {
  const { token } = useAuth();
  const [storeList, setStoreList] = useState<StoreType[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [connectOpen, setConnectOpen] = useState(false);
  const [domain, setDomain] = useState("");
  const [connecting, setConnecting] = useState(false);
  const [connectError, setConnectError] = useState<string | null>(null);

  const [disconnectStore, setDisconnectStore] = useState<StoreType | null>(null);
  const [disconnecting, setDisconnecting] = useState(false);

  const fetchStores = useCallback(async () => {
    if (!token) return;
    try {
      const data = await stores.list(token);
      setStoreList(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load stores");
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    fetchStores();
  }, [fetchStores]);

  async function handleConnect(e: React.FormEvent) {
    e.preventDefault();
    if (!token) return;
    setConnectError(null);
    setConnecting(true);

    try {
      const cleanDomain = domain
        .replace(/^https?:\/\//, "")
        .replace(/\.myshopify\.com.*$/, "")
        .trim();
      await stores.connect(token, { shopify_domain: cleanDomain });
      setConnectOpen(false);
      setDomain("");
      await fetchStores();
    } catch (err) {
      setConnectError(err instanceof Error ? err.message : "Connection failed");
    } finally {
      setConnecting(false);
    }
  }

  async function handleDisconnect() {
    if (!token || !disconnectStore) return;
    setDisconnecting(true);
    try {
      await stores.disconnect(token, disconnectStore.id);
      setStoreList((prev) => prev.filter((s) => s.id !== disconnectStore.id));
      setDisconnectStore(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Disconnect failed");
    } finally {
      setDisconnecting(false);
    }
  }

  function getStoreInitials(name: string) {
    return name
      .split(/\s+/)
      .map((w) => w[0])
      .join("")
      .toUpperCase()
      .slice(0, 2);
  }

  return (
    <motion.div
      className="space-y-6"
      variants={container}
      initial="hidden"
      animate="show"
    >
      <motion.div variants={fadeUp} className="flex items-center justify-between">
        <div>
          <h1 className="text-display-sm text-text-primary">Stores</h1>
          <p className="text-body-md text-text-secondary mt-1">
            Manage your connected Shopify stores
          </p>
        </div>
        <Button onClick={() => setConnectOpen(true)}>
          <Plus className="h-4 w-4" />
          Connect Store
        </Button>
      </motion.div>

      {error && (
        <motion.div
          variants={fadeUp}
          className="rounded-xl border border-danger/20 bg-danger/5 px-5 py-3 text-sm text-danger"
        >
          {error}
        </motion.div>
      )}

      <motion.div variants={fadeUp}>
        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {Array.from({ length: 2 }).map((_, i) => (
              <div
                key={i}
                className="rounded-xl border border-surface-border bg-surface p-5 space-y-4"
              >
                <div className="flex items-start gap-3">
                  <Skeleton className="h-12 w-12 shrink-0" />
                  <div className="flex-1 space-y-2">
                    <Skeleton className="h-5 w-32" />
                    <Skeleton className="h-3.5 w-48" />
                  </div>
                  <Skeleton className="h-5 w-16" />
                </div>
                <div className="flex gap-4">
                  <Skeleton className="h-3.5 w-24" />
                  <Skeleton className="h-3.5 w-32" />
                </div>
                <div className="flex gap-2 pt-3 border-t border-surface-border">
                  <Skeleton className="h-8 w-24" />
                </div>
              </div>
            ))}
          </div>
        ) : storeList.length === 0 ? (
          <EmptyState
            icon={Store}
            title="No stores connected"
            description="Connect your Shopify store to start monitoring products for recalls."
            action={
              <Button onClick={() => setConnectOpen(true)}>
                <Plus className="h-4 w-4" />
                Connect Your First Store
              </Button>
            }
          />
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <AnimatePresence mode="popLayout">
              {storeList.map((store) => (
                <motion.div
                  key={store.id}
                  layout
                  initial={{ opacity: 0, scale: 0.96 }}
                  animate={{ opacity: 1, scale: 1 }}
                  exit={{ opacity: 0, scale: 0.96 }}
                  transition={{ duration: 0.2 }}
                >
                  <Card className="transition-colors hover:bg-surface-hover/50">
                    <CardContent className="space-y-4">
                      <div className="flex items-start justify-between">
                        <div className="flex items-center gap-3">
                          <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-white/[0.04] border border-surface-border">
                            <span className="text-sm font-bold text-text-secondary">
                              {getStoreInitials(store.store_name)}
                            </span>
                          </div>
                          <div className="min-w-0">
                            <h3 className="text-heading-sm text-text-primary truncate">
                              {store.store_name}
                            </h3>
                            <p className="text-body-sm text-text-muted truncate flex items-center gap-1">
                              {store.shopify_domain}
                              <ExternalLink className="h-3 w-3 shrink-0 opacity-50" />
                            </p>
                          </div>
                        </div>
                        <Badge variant={store.is_active ? "success" : "danger"}>
                          {store.is_active ? "Active" : "Disconnected"}
                        </Badge>
                      </div>

                      <div className="flex items-center gap-5 text-body-sm text-text-muted">
                        <span className="flex items-center gap-1.5">
                          <Package className="h-3.5 w-3.5" />
                          {store.product_count} products
                        </span>
                        <span className="flex items-center gap-1.5">
                          Connected {formatRelativeTime(store.created_at)}
                        </span>
                      </div>

                      <div className="flex items-center gap-2 pt-3 border-t border-surface-border">
                        <Button
                          variant="danger"
                          size="sm"
                          onClick={() => setDisconnectStore(store)}
                        >
                          <Unplug className="h-3.5 w-3.5" />
                          Disconnect
                        </Button>
                      </div>
                    </CardContent>
                  </Card>
                </motion.div>
              ))}
            </AnimatePresence>
          </div>
        )}
      </motion.div>

      {/* Connect Store Modal */}
      <Modal open={connectOpen} onOpenChange={setConnectOpen}>
        <ModalContent>
          <ModalHeader>
            <ModalTitle>Connect Shopify Store</ModalTitle>
          </ModalHeader>
          <form onSubmit={handleConnect} className="space-y-4">
            {connectError && (
              <div className="rounded-lg bg-danger/5 border border-danger/20 px-4 py-3 text-sm text-danger">
                {connectError}
              </div>
            )}
            <Input
              label="Shopify Store Domain"
              value={domain}
              onChange={(e) => setDomain(e.target.value)}
              required
              placeholder="your-store-name"
              helperText="Enter your store name (e.g., 'your-store'). The .myshopify.com suffix is added automatically."
            />
            <div className="flex items-start gap-2.5 rounded-lg bg-white/[0.03] border border-surface-border p-3.5">
              <Info className="h-4 w-4 text-text-muted shrink-0 mt-0.5" />
              <p className="text-xs text-text-muted leading-relaxed">
                You&apos;ll be redirected to Shopify to authorize the connection. HaltSKU will
                read your product catalog to match against recalls. No customer data is accessed.
              </p>
            </div>
            <ModalFooter>
              <Button
                type="button"
                variant="ghost"
                onClick={() => { setConnectOpen(false); setConnectError(null); }}
              >
                Cancel
              </Button>
              <Button type="submit" disabled={connecting || !domain.trim()}>
                {connecting && <Loader2 className="h-4 w-4 animate-spin" />}
                {connecting ? "Connecting..." : "Connect"}
              </Button>
            </ModalFooter>
          </form>
        </ModalContent>
      </Modal>

      {/* Disconnect Confirmation Modal */}
      <Modal open={!!disconnectStore} onOpenChange={(open) => { if (!open) setDisconnectStore(null); }}>
        <ModalContent>
          <ModalHeader>
            <ModalTitle>Disconnect Store</ModalTitle>
          </ModalHeader>
          <p className="text-sm text-text-secondary">
            Are you sure you want to disconnect{" "}
            <span className="font-medium text-text-primary">{disconnectStore?.store_name}</span>?
            This will stop recall monitoring for all products in this store.
          </p>
          <ModalFooter>
            <Button variant="ghost" onClick={() => setDisconnectStore(null)}>
              Cancel
            </Button>
            <Button
              variant="danger-solid"
              onClick={handleDisconnect}
              disabled={disconnecting}
            >
              {disconnecting && <Loader2 className="h-4 w-4 animate-spin" />}
              {disconnecting ? "Disconnecting..." : "Disconnect"}
            </Button>
          </ModalFooter>
        </ModalContent>
      </Modal>
    </motion.div>
  );
}
