"use client";

import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  User,
  Building2,
  Bell,
  Key,
  Trash2,
  Edit3,
  Copy,
  Check,
  Plus,
  AlertTriangle,
  Shield,
  Mail,
  Newspaper,
  Target,
  Users,
  Calendar,
  X,
} from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { cn, formatDate, getInitials } from "@/lib/utils";
import SettingsTabNav, { type TabItem } from "@/components/settings-tab-nav";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import { StatCard } from "@/components/ui/stat-card";

const tabs: TabItem[] = [
  { key: "profile", label: "Profile", icon: User },
  { key: "organization", label: "Organization", icon: Building2 },
  { key: "notifications", label: "Notifications", icon: Bell },
  { key: "api-keys", label: "API Keys", icon: Key },
  { key: "danger", label: "Danger Zone", icon: Trash2 },
];

interface NotificationSettings {
  email_notifications: boolean;
  match_alerts: boolean;
  weekly_digest: boolean;
}

interface ApiKey {
  id: string;
  name: string;
  prefix: string;
  created_at: string;
  last_used_at: string | null;
  is_active: boolean;
}

const MOCK_API_KEYS: ApiKey[] = [
  {
    id: "1",
    name: "Production Key",
    prefix: "hsk_prod_",
    created_at: "2026-03-15T10:00:00Z",
    last_used_at: "2026-07-11T14:30:00Z",
    is_active: true,
  },
  {
    id: "2",
    name: "Development Key",
    prefix: "hsk_dev_",
    created_at: "2026-05-20T08:00:00Z",
    last_used_at: "2026-07-10T09:15:00Z",
    is_active: true,
  },
  {
    id: "3",
    name: "Staging Key",
    prefix: "hsk_stg_",
    created_at: "2026-06-01T12:00:00Z",
    last_used_at: null,
    is_active: false,
  },
];

const fadeIn = {
  hidden: { opacity: 0, y: 8 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.25, ease: "easeOut" as const } },
  exit: { opacity: 0, y: -8, transition: { duration: 0.15 } },
};

function Modal({
  isOpen,
  onClose,
  title,
  children,
  size = "md",
}: {
  isOpen: boolean;
  onClose: () => void;
  title: string;
  children: React.ReactNode;
  size?: "sm" | "md" | "lg";
}) {
  const sizeClass = { sm: "max-w-sm", md: "max-w-md", lg: "max-w-lg" }[size];

  useEffect(() => {
    if (isOpen) {
      document.body.style.overflow = "hidden";
    }
    return () => {
      document.body.style.overflow = "";
    };
  }, [isOpen]);

  if (!isOpen) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        className={cn(
          "bg-surface-elevated border border-surface-border rounded-xl shadow-modal w-full animate-scale-in",
          sizeClass
        )}
      >
        <div className="flex items-center justify-between px-6 py-4 border-b border-surface-border">
          <h2 className="text-heading-lg text-text-primary">{title}</h2>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-text-muted hover:text-text-primary hover:bg-surface-hover transition-colors"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
        <div className="p-6">{children}</div>
      </div>
    </div>
  );
}

function ProfileTab() {
  const { user } = useAuth();
  const [editOpen, setEditOpen] = useState(false);
  const [name, setName] = useState(user?.full_name || "");
  const [email, setEmail] = useState(user?.email || "");
  const [saving, setSaving] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  useEffect(() => {
    if (user) {
      setName(user.full_name);
      setEmail(user.email);
    }
  }, [user]);

  const handleSave = async () => {
    setSaving(true);
    await new Promise((r) => setTimeout(r, 800));
    setSaving(false);
    setEditOpen(false);
    setToast("Profile updated successfully");
    setTimeout(() => setToast(null), 3000);
  };

  if (!user) return null;

  return (
    <motion.div variants={fadeIn} initial="hidden" animate="visible" exit="exit">
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle>Profile Information</CardTitle>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => setEditOpen(true)}
            >
              <Edit3 className="h-4 w-4" />
              Edit Profile
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          <div className="flex items-start gap-5">
            <div className="h-16 w-16 rounded-full bg-white text-black flex items-center justify-center text-display-sm font-bold shrink-0">
              {getInitials(user.full_name)}
            </div>
            <div className="space-y-4 flex-1">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <p className="text-caption text-text-muted mb-1">Full Name</p>
                  <p className="text-body-md text-text-primary">{user.full_name}</p>
                </div>
                <div>
                  <p className="text-caption text-text-muted mb-1">Email</p>
                  <p className="text-body-md text-text-primary">{user.email}</p>
                </div>
                <div>
                  <p className="text-caption text-text-muted mb-1">Role</p>
                  <Badge variant="default">{user.role}</Badge>
                </div>
                <div>
                  <p className="text-caption text-text-muted mb-1">Organization ID</p>
                  <p className="text-body-sm text-text-muted font-mono truncate">
                    {user.organization_id}
                  </p>
                </div>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      <Modal isOpen={editOpen} onClose={() => setEditOpen(false)} title="Edit Profile">
        <div className="space-y-4">
          <Input
            label="Full Name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Enter your full name"
          />
          <Input
            label="Email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="Enter your email"
          />
          <div className="flex justify-end gap-3 pt-2">
            <Button variant="secondary" onClick={() => setEditOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleSave} disabled={saving}>
              {saving ? "Saving..." : "Save Changes"}
            </Button>
          </div>
        </div>
      </Modal>

      <AnimatePresence>
        {toast && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 20 }}
            className="fixed bottom-6 right-6 z-50 flex items-center gap-2 px-4 py-3 bg-success/10 border border-success/20 text-success rounded-xl shadow-elevated"
          >
            <Check className="h-4 w-4" />
            <span className="text-body-sm font-medium">{toast}</span>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

function OrganizationTab() {
  const { user } = useAuth();
  const orgName = "HaltSKU Inc.";
  const slug = "haltsku-inc";

  return (
    <motion.div variants={fadeIn} initial="hidden" animate="visible" exit="exit">
      <Card>
        <CardHeader>
          <CardTitle>Organization Details</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-5">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
              <div className="space-y-1">
                <p className="text-caption text-text-muted">Organization Name</p>
                <p className="text-body-md text-text-primary">{orgName}</p>
              </div>
              <div className="space-y-1">
                <p className="text-caption text-text-muted">Slug</p>
                <p className="text-body-sm text-text-secondary font-mono bg-surface-muted px-3 py-1.5 rounded-lg inline-block">
                  {slug}
                </p>
              </div>
              <div className="space-y-1">
                <p className="text-caption text-text-muted">Created</p>
                <div className="flex items-center gap-2">
                  <Calendar className="h-4 w-4 text-text-muted" />
                  <p className="text-body-md text-text-primary">
                    {formatDate("2026-01-15T00:00:00Z")}
                  </p>
                </div>
              </div>
              <div className="space-y-1">
                <p className="text-caption text-text-muted">Members</p>
                <div className="flex items-center gap-2">
                  <Users className="h-4 w-4 text-text-muted" />
                  <p className="text-body-md text-text-primary">3 members</p>
                </div>
              </div>
            </div>

            <div className="border-t border-surface-border pt-5">
              <div className="flex items-center gap-2 mb-3">
                <Shield className="h-4 w-4 text-text-muted" />
                <p className="text-heading-sm text-text-primary">Team Members</p>
              </div>
              <div className="space-y-2">
                {[
                  { name: user?.full_name || "You", email: user?.email, role: "Owner" },
                  { name: "Sarah Chen", email: "sarah@haltsku.com", role: "Admin" },
                  { name: "Mike Johnson", email: "mike@haltsku.com", role: "Viewer" },
                ].map((member, i) => (
                  <div
                    key={i}
                    className="flex items-center justify-between p-3 rounded-lg bg-surface-muted border border-surface-border"
                  >
                    <div className="flex items-center gap-3">
                      <div className="h-8 w-8 rounded-full bg-white/10 flex items-center justify-center text-body-sm font-medium text-text-primary">
                        {getInitials(member.name)}
                      </div>
                      <div>
                        <p className="text-body-sm text-text-primary">{member.name}</p>
                        <p className="text-caption text-text-muted">{member.email}</p>
                      </div>
                    </div>
                    <Badge variant="muted">{member.role}</Badge>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}

function NotificationsTab() {
  const [settings, setSettings] = useState<NotificationSettings>({
    email_notifications: true,
    match_alerts: true,
    weekly_digest: false,
  });
  const [saving, setSaving] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  const toggle = (key: keyof NotificationSettings) => {
    setSettings((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const handleSave = async () => {
    setSaving(true);
    await new Promise((r) => setTimeout(r, 600));
    setSaving(false);
    setToast("Notification preferences saved");
    setTimeout(() => setToast(null), 3000);
  };

  const items: {
    key: keyof NotificationSettings;
    icon: React.ReactNode;
    title: string;
    description: string;
  }[] = [
    {
      key: "email_notifications",
      icon: <Mail className="h-5 w-5" />,
      title: "Email Notifications",
      description: "Receive email alerts for important account activity and system updates.",
    },
    {
      key: "match_alerts",
      icon: <Target className="h-5 w-5" />,
      title: "Match Alerts",
      description: "Get notified immediately when a product recall match is detected.",
    },
    {
      key: "weekly_digest",
      icon: <Newspaper className="h-5 w-5" />,
      title: "Weekly Digest",
      description: "Receive a weekly summary of all recall monitoring activity.",
    },
  ];

  return (
    <motion.div variants={fadeIn} initial="hidden" animate="visible" exit="exit">
      <Card>
        <CardHeader>
          <CardTitle>Notification Preferences</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-1">
            {items.map((item) => (
              <div
                key={item.key}
                className="flex items-center justify-between p-4 rounded-lg hover:bg-surface-hover transition-colors"
              >
                <div className="flex items-center gap-4">
                  <div className="text-text-muted">{item.icon}</div>
                  <div>
                    <p className="text-body-md text-text-primary font-medium">
                      {item.title}
                    </p>
                    <p className="text-body-sm text-text-muted">{item.description}</p>
                  </div>
                </div>
                <Switch
                  checked={settings[item.key]}
                  onCheckedChange={() => toggle(item.key)}
                />
              </div>
            ))}
          </div>

          <div className="flex justify-end mt-6 pt-4 border-t border-surface-border">
            <Button onClick={handleSave} disabled={saving}>
              <Check className="h-4 w-4" />
              {saving ? "Saving..." : "Save Preferences"}
            </Button>
          </div>
        </CardContent>
      </Card>

      <AnimatePresence>
        {toast && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 20 }}
            className="fixed bottom-6 right-6 z-50 flex items-center gap-2 px-4 py-3 bg-success/10 border border-success/20 text-success rounded-xl shadow-elevated"
          >
            <Check className="h-4 w-4" />
            <span className="text-body-sm font-medium">{toast}</span>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

function ApiKeysTab() {
  const [keys, setKeys] = useState<ApiKey[]>(MOCK_API_KEYS);
  const [createOpen, setCreateOpen] = useState(false);
  const [newKeyName, setNewKeyName] = useState("");
  const [newKeyPermissions, setNewKeyPermissions] = useState({
    read: true,
    write: false,
    admin: false,
  });
  const [creating, setCreating] = useState(false);
  const [createdKey, setCreatedKey] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const handleCreate = async () => {
    if (!newKeyName.trim()) return;
    setCreating(true);
    await new Promise((r) => setTimeout(r, 1000));
    const prefix = `hsk_${newKeyName.toLowerCase().replace(/\s+/g, "_").slice(0, 4)}_`;
    const randomKey = `${prefix}${Array.from({ length: 32 }, () =>
      "abcdefghijklmnopqrstuvwxyz0123456789".charAt(
        Math.floor(Math.random() * 36)
      )
    ).join("")}`;
    const newApiKey: ApiKey = {
      id: String(keys.length + 1),
      name: newKeyName,
      prefix,
      created_at: new Date().toISOString(),
      last_used_at: null,
      is_active: true,
    };
    setKeys((prev) => [newApiKey, ...prev]);
    setCreatedKey(randomKey);
    setCreating(false);
    setNewKeyName("");
    setNewKeyPermissions({ read: true, write: false, admin: false });
  };

  const copyToClipboard = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const closeCreateModal = () => {
    setCreateOpen(false);
    setCreatedKey(null);
    setNewKeyName("");
    setNewKeyPermissions({ read: true, write: false, admin: false });
  };

  return (
    <motion.div variants={fadeIn} initial="hidden" animate="visible" exit="exit">
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle>API Keys</CardTitle>
            <Button
              size="sm"
              onClick={() => setCreateOpen(true)}
            >
              <Plus className="h-4 w-4" />
              Create API Key
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full text-left">
              <thead>
                <tr className="border-b border-surface-border">
                  <th className="pb-3 text-caption font-medium text-text-muted">Name</th>
                  <th className="pb-3 text-caption font-medium text-text-muted">Prefix</th>
                  <th className="pb-3 text-caption font-medium text-text-muted">Created</th>
                  <th className="pb-3 text-caption font-medium text-text-muted">Last Used</th>
                  <th className="pb-3 text-caption font-medium text-text-muted">Status</th>
                  <th className="pb-3 text-caption font-medium text-text-muted text-right">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-border">
                {keys.map((key) => (
                  <tr key={key.id} className="hover:bg-surface-hover/50 transition-colors">
                    <td className="py-3.5 text-body-sm text-text-primary font-medium">
                      {key.name}
                    </td>
                    <td className="py-3.5">
                      <code className="text-body-sm text-text-secondary font-mono bg-surface-muted px-2 py-0.5 rounded">
                        {key.prefix}...
                      </code>
                    </td>
                    <td className="py-3.5 text-body-sm text-text-secondary">
                      {formatDate(key.created_at)}
                    </td>
                    <td className="py-3.5 text-body-sm text-text-secondary">
                      {key.last_used_at ? formatDate(key.last_used_at) : "Never"}
                    </td>
                    <td className="py-3.5">
                      <Badge variant={key.is_active ? "success" : "muted"}>
                        {key.is_active ? "Active" : "Inactive"}
                      </Badge>
                    </td>
                    <td className="py-3.5 text-right">
                      <button
                        onClick={() =>
                          copyToClipboard(`${key.prefix}${"x".repeat(24)}`, key.id)
                        }
                        className="p-1.5 rounded-lg text-text-muted hover:text-text-primary hover:bg-surface-hover transition-colors"
                      >
                        {copiedId === key.id ? (
                          <Check className="h-4 w-4 text-success" />
                        ) : (
                          <Copy className="h-4 w-4" />
                        )}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      <Modal isOpen={createOpen} onClose={closeCreateModal} title="Create API Key" size="lg">
        {!createdKey ? (
          <div className="space-y-5">
            <Input
              label="Key Name"
              value={newKeyName}
              onChange={(e) => setNewKeyName(e.target.value)}
              placeholder="e.g. Production Key"
            />

            <div>
              <p className="text-body-sm font-medium text-text-secondary mb-3">Permissions</p>
              <div className="space-y-2">
                {(
                  Object.entries(newKeyPermissions) as [
                    keyof typeof newKeyPermissions,
                    boolean,
                  ][]
                ).map(([perm, enabled]) => (
                  <label
                    key={perm}
                    className="flex items-center gap-3 p-3 rounded-lg border border-surface-border hover:bg-surface-hover cursor-pointer transition-colors"
                  >
                    <div
                      className={cn(
                        "h-4 w-4 rounded border-2 flex items-center justify-center transition-colors",
                        enabled
                          ? "bg-white border-white"
                          : "border-text-muted bg-transparent"
                      )}
                    >
                      {enabled && <Check className="h-3 w-3 text-black" />}
                    </div>
                    <input
                      type="checkbox"
                      checked={enabled}
                      onChange={() =>
                        setNewKeyPermissions((prev) => ({
                          ...prev,
                          [perm]: !prev[perm],
                        }))
                      }
                      className="sr-only"
                    />
                    <span className="text-body-md text-text-primary capitalize">{perm}</span>
                  </label>
                ))}
              </div>
            </div>

            <div className="flex justify-end gap-3 pt-2">
              <Button variant="secondary" onClick={closeCreateModal}>
                Cancel
              </Button>
              <Button onClick={handleCreate} disabled={creating || !newKeyName.trim()}>
                {creating ? "Creating..." : "Create Key"}
              </Button>
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="p-4 rounded-lg bg-warning/10 border border-warning/20 flex items-start gap-3">
              <AlertTriangle className="h-5 w-5 text-warning shrink-0 mt-0.5" />
              <div>
                <p className="text-body-sm font-medium text-warning">Copy your key now</p>
                <p className="text-body-sm text-text-muted mt-1">
                  This key will only be shown once. Store it securely.
                </p>
              </div>
            </div>

            <div className="flex items-center gap-2 p-3 rounded-lg bg-surface-muted border border-surface-border">
              <code className="flex-1 text-body-sm text-text-primary font-mono break-all">
                {createdKey}
              </code>
              <button
                onClick={() => copyToClipboard(createdKey, "new")}
                className="p-2 rounded-lg text-text-muted hover:text-text-primary hover:bg-surface-hover transition-colors shrink-0"
              >
                {copiedId === "new" ? (
                  <Check className="h-4 w-4 text-success" />
                ) : (
                  <Copy className="h-4 w-4" />
                )}
              </button>
            </div>

            <div className="flex justify-end pt-2">
              <Button onClick={closeCreateModal}>Done</Button>
            </div>
          </div>
        )}
      </Modal>
    </motion.div>
  );
}

function DangerZoneTab() {
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [confirmText, setConfirmText] = useState("");
  const [deleting, setDeleting] = useState(false);

  const handleDelete = async () => {
    if (confirmText !== "DELETE") return;
    setDeleting(true);
    await new Promise((r) => setTimeout(r, 1500));
    setDeleting(false);
    setDeleteOpen(false);
    setConfirmText("");
  };

  return (
    <motion.div variants={fadeIn} initial="hidden" animate="visible" exit="exit">
      <Card className="border-danger/20">
        <CardHeader>
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-danger/10">
              <AlertTriangle className="h-5 w-5 text-danger" />
            </div>
            <div>
              <CardTitle className="text-danger">Danger Zone</CardTitle>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            <div className="p-4 rounded-lg bg-danger/5 border border-danger/10">
              <h4 className="text-body-md font-medium text-text-primary mb-1">
                Delete Organization
              </h4>
              <p className="text-body-sm text-text-muted mb-4">
                Permanently delete this organization and all of its data. This action cannot be
                undone. All stores, products, matches, and API keys will be removed.
              </p>
              <Button
                variant="danger"
                size="sm"
                onClick={() => setDeleteOpen(true)}
              >
                <Trash2 className="h-4 w-4" />
                Delete Organization
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      <Modal
        isOpen={deleteOpen}
        onClose={() => {
          setDeleteOpen(false);
          setConfirmText("");
        }}
        title="Delete Organization"
        size="lg"
      >
        <div className="space-y-4">
          <div className="p-4 rounded-lg bg-danger/10 border border-danger/20">
            <div className="flex items-start gap-3">
              <AlertTriangle className="h-5 w-5 text-danger shrink-0 mt-0.5" />
              <div>
                <p className="text-body-md font-medium text-danger">
                  This is irreversible
                </p>
                <p className="text-body-sm text-text-muted mt-1">
                  All data associated with this organization will be permanently deleted.
                </p>
              </div>
            </div>
          </div>

          <div>
            <p className="text-body-sm text-text-secondary mb-2">
              Type <span className="font-mono font-bold text-danger">DELETE</span> to
              confirm:
            </p>
            <Input
              value={confirmText}
              onChange={(e) => setConfirmText(e.target.value)}
              placeholder='Type "DELETE" to confirm'
            />
          </div>

          <div className="flex justify-end gap-3 pt-2">
            <Button
              variant="secondary"
              onClick={() => {
                setDeleteOpen(false);
                setConfirmText("");
              }}
            >
              Cancel
            </Button>
            <Button
              variant="danger"
              onClick={handleDelete}
              disabled={deleting || confirmText !== "DELETE"}
            >
              {deleting ? "Deleting..." : "Delete Organization"}
            </Button>
          </div>
        </div>
      </Modal>
    </motion.div>
  );
}

export default function SettingsPage() {
  const [activeTab, setActiveTab] = useState("profile");

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-display-sm text-text-primary">Settings</h1>
        <p className="text-body-md text-text-muted mt-1">
          Manage your account and organization preferences
        </p>
      </div>

      <SettingsTabNav tabs={tabs} activeTab={activeTab} onTabChange={setActiveTab} />

      <AnimatePresence mode="wait">
        {activeTab === "profile" && <ProfileTab key="profile" />}
        {activeTab === "organization" && <OrganizationTab key="organization" />}
        {activeTab === "notifications" && <NotificationsTab key="notifications" />}
        {activeTab === "api-keys" && <ApiKeysTab key="api-keys" />}
        {activeTab === "danger" && <DangerZoneTab key="danger" />}
      </AnimatePresence>
    </div>
  );
}
