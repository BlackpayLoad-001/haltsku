"use client";

import { useState } from "react";
import { motion } from "framer-motion";
import {
  CreditCard,
  Check,
  ExternalLink,
  ArrowUpRight,
  ArrowDownRight,
  Zap,
  Building2,
  Star,
  FileText,
  Receipt,
  Package,
  GitCompare,
  Activity,
  Lock,
} from "lucide-react";
import { cn, formatDate, formatNumber } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

type PlanTier = "starter" | "pro" | "enterprise";

interface Plan {
  id: PlanTier;
  name: string;
  price: number;
  period: string;
  features: string[];
  icon: React.ReactNode;
}

const plans: Plan[] = [
  {
    id: "starter",
    name: "Starter",
    price: 0,
    period: "forever",
    icon: <Package className="h-6 w-6" />,
    features: [
      "1 store connection",
      "100 products monitored",
      "500 matching checks/mo",
      "1,000 API calls/mo",
      "Email support",
      "Weekly digest",
    ],
  },
  {
    id: "pro",
    name: "Pro",
    price: 49,
    period: "month",
    icon: <Zap className="h-6 w-6" />,
    features: [
      "5 store connections",
      "5,000 products monitored",
      "10,000 matching checks/mo",
      "50,000 API calls/mo",
      "Priority support",
      "Real-time alerts",
      "Custom integrations",
    ],
  },
  {
    id: "enterprise",
    name: "Enterprise",
    price: 199,
    period: "month",
    icon: <Building2 className="h-6 w-6" />,
    features: [
      "Unlimited stores",
      "Unlimited products",
      "Unlimited matching checks",
      "500,000 API calls/mo",
      "Dedicated support",
      "Real-time alerts",
      "Custom integrations",
      "SSO & SAML",
      "SLA guarantee",
    ],
  },
];

interface UsageData {
  products_scanned: { used: number; limit: number };
  matching_checks: { used: number; limit: number };
  api_calls: { used: number; limit: number };
}

const usageData: UsageData = {
  products_scanned: { used: 2847, limit: 5000 },
  matching_checks: { used: 6420, limit: 10000 },
  api_calls: { used: 31500, limit: 50000 },
};

interface PaymentHistoryEntry {
  id: string;
  date: string;
  amount: number;
  status: "paid" | "pending" | "failed";
  invoice_url: string;
  description: string;
}

const paymentHistory: PaymentHistoryEntry[] = [
  {
    id: "1",
    date: "2026-07-01T00:00:00Z",
    amount: 49.0,
    status: "paid",
    invoice_url: "#",
    description: "Pro Plan - July 2026",
  },
  {
    id: "2",
    date: "2026-06-01T00:00:00Z",
    amount: 49.0,
    status: "paid",
    invoice_url: "#",
    description: "Pro Plan - June 2026",
  },
  {
    id: "3",
    date: "2026-05-01T00:00:00Z",
    amount: 49.0,
    status: "paid",
    invoice_url: "#",
    description: "Pro Plan - May 2026",
  },
  {
    id: "4",
    date: "2026-04-01T00:00:00Z",
    amount: 0,
    status: "paid",
    invoice_url: "#",
    description: "Starter Plan - Free",
  },
];

const fadeIn = {
  hidden: { opacity: 0, y: 8 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.25, ease: "easeOut" as const } },
};

const staggerContainer = {
  hidden: {},
  visible: {
    transition: { staggerChildren: 0.08 },
  },
};

const staggerItem = {
  hidden: { opacity: 0, y: 12 },
  visible: { opacity: 1, y: 0 },
};

function UsageBar({
  label,
  used,
  limit,
  icon,
}: {
  label: string;
  used: number;
  limit: number;
  icon: React.ReactNode;
}) {
  const percentage = limit === Infinity ? 0 : Math.min((used / limit) * 100, 100);
  const isHigh = percentage > 80;

  const formatValue = (n: number) =>
    n >= 1000 ? `${(n / 1000).toFixed(1)}k` : String(n);

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="text-text-muted">{icon}</span>
          <span className="text-body-sm text-text-primary font-medium">{label}</span>
        </div>
        <span className="text-body-sm text-text-secondary">
          {formatValue(used)}{" "}
          <span className="text-text-muted">/ {formatValue(limit)}</span>
        </span>
      </div>
      <div className="h-2 bg-surface-muted rounded-full overflow-hidden">
        <motion.div
          initial={{ width: 0 }}
          animate={{ width: `${percentage}%` }}
          transition={{ duration: 0.8, ease: [0.4, 0, 0.2, 1], delay: 0.2 }}
          className={cn(
            "h-full rounded-full transition-colors",
            isHigh ? "bg-warning" : "bg-white"
          )}
        />
      </div>
    </div>
  );
}

function CurrentPlanSection() {
  const currentPlan: PlanTier = "pro";
  const plan = plans.find((p) => p.id === currentPlan)!;

  return (
    <motion.div variants={fadeIn} initial="hidden" animate="visible">
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle>Current Plan</CardTitle>
            <Badge variant="default">{plan.name}</Badge>
          </div>
        </CardHeader>
        <CardContent>
          <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4">
            <div>
              <div className="flex items-baseline gap-1">
                <span className="text-display-md text-text-primary">${plan.price}</span>
                {plan.price > 0 && (
                  <span className="text-body-md text-text-muted">/{plan.period}</span>
                )}
              </div>
              <p className="text-body-sm text-text-muted mt-1">
                Current period ends{" "}
                <span className="text-text-secondary">August 1, 2026</span>
              </p>
            </div>
            <Button
              variant="secondary"
              size="sm"
            >
              <ExternalLink className="h-4 w-4" />
              Manage Subscription
            </Button>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}

function UsageSection() {
  return (
    <motion.div variants={fadeIn} initial="hidden" animate="visible">
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle>Usage</CardTitle>
            <span className="text-caption text-text-muted">Current billing period</span>
          </div>
        </CardHeader>
        <CardContent>
          <div className="space-y-5">
            <UsageBar
              label="Products Scanned"
              used={usageData.products_scanned.used}
              limit={usageData.products_scanned.limit}
              icon={<Package className="h-4 w-4" />}
            />
            <UsageBar
              label="Matching Checks"
              used={usageData.matching_checks.used}
              limit={usageData.matching_checks.limit}
              icon={<GitCompare className="h-4 w-4" />}
            />
            <UsageBar
              label="API Calls"
              used={usageData.api_calls.used}
              limit={usageData.api_calls.limit}
              icon={<Activity className="h-4 w-4" />}
            />
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}

function PlansSection() {
  const currentPlan: PlanTier = "pro";

  return (
    <motion.div variants={fadeIn} initial="hidden" animate="visible">
      <div className="mb-4">
        <h2 className="text-heading-lg text-text-primary">Available Plans</h2>
        <p className="text-body-sm text-text-muted mt-1">
          Choose the plan that best fits your business needs
        </p>
      </div>
      <motion.div
        className="grid grid-cols-1 md:grid-cols-3 gap-4"
        variants={staggerContainer}
        initial="hidden"
        animate="visible"
      >
        {plans.map((plan) => {
          const isCurrent = plan.id === currentPlan;
          const currentIdx = plans.findIndex((p) => p.id === currentPlan);
          const planIdx = plans.findIndex((p) => p.id === plan.id);
          const isUpgrade = planIdx > currentIdx;
          const isDowngrade = planIdx < currentIdx;

          return (
            <motion.div key={plan.id} variants={staggerItem}>
              <Card
                className={cn(
                  "relative",
                  isCurrent && "border-white/30 shadow-glow"
                )}
              >
                {isCurrent && (
                  <div className="absolute -top-3 left-1/2 -translate-x-1/2">
                    <Badge variant="default">
                      <Star className="h-3 w-3" />
                      Current Plan
                    </Badge>
                  </div>
                )}
                <CardHeader>
                  <div className="flex items-center gap-3">
                    <div
                      className={cn(
                        "p-2 rounded-lg",
                        isCurrent ? "bg-white/10 text-white" : "bg-surface-muted text-text-muted"
                      )}
                    >
                      {plan.icon}
                    </div>
                    <div>
                      <CardTitle>{plan.name}</CardTitle>
                    </div>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    <div className="flex items-baseline gap-1">
                      <span className="text-display-sm text-text-primary">
                        {plan.price === 0 ? "Free" : `$${plan.price}`}
                      </span>
                      {plan.price > 0 && (
                        <span className="text-body-sm text-text-muted">
                          /{plan.period}
                        </span>
                      )}
                    </div>

                    <ul className="space-y-2">
                      {plan.features.map((feature, i) => (
                        <li key={i} className="flex items-start gap-2">
                          <Check className="h-4 w-4 text-success shrink-0 mt-0.5" />
                          <span className="text-body-sm text-text-secondary">
                            {feature}
                          </span>
                        </li>
                      ))}
                    </ul>

                    <div className="pt-2">
                      {isCurrent ? (
                        <Button variant="secondary" className="w-full" disabled>
                          Current Plan
                        </Button>
                      ) : isUpgrade ? (
                        <Button className="w-full">
                          Upgrade
                          <ArrowUpRight className="h-4 w-4" />
                        </Button>
                      ) : (
                        <Button
                          variant="ghost"
                          className="w-full"
                        >
                          Downgrade
                          <ArrowDownRight className="h-4 w-4" />
                        </Button>
                      )}
                    </div>
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          );
        })}
      </motion.div>
    </motion.div>
  );
}

function PaymentHistorySection() {
  const statusVariant: Record<string, "success" | "warning" | "danger"> = {
    paid: "success",
    pending: "warning",
    failed: "danger",
  };

  return (
    <motion.div variants={fadeIn} initial="hidden" animate="visible">
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Receipt className="h-5 w-5 text-text-muted" />
              <CardTitle>Payment History</CardTitle>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {paymentHistory.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full text-left">
                <thead>
                  <tr className="border-b border-surface-border">
                    <th className="pb-3 text-caption font-medium text-text-muted">Date</th>
                    <th className="pb-3 text-caption font-medium text-text-muted">
                      Description
                    </th>
                    <th className="pb-3 text-caption font-medium text-text-muted">Amount</th>
                    <th className="pb-3 text-caption font-medium text-text-muted">Status</th>
                    <th className="pb-3 text-caption font-medium text-text-muted text-right">
                      Invoice
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-surface-border">
                  {paymentHistory.map((entry) => (
                    <tr
                      key={entry.id}
                      className="hover:bg-surface-hover/50 transition-colors"
                    >
                      <td className="py-3.5 text-body-sm text-text-secondary">
                        {formatDate(entry.date)}
                      </td>
                      <td className="py-3.5 text-body-sm text-text-primary">
                        {entry.description}
                      </td>
                      <td className="py-3.5 text-body-sm text-text-primary font-medium">
                        {entry.amount === 0 ? "\u2014" : `$${entry.amount.toFixed(2)}`}
                      </td>
                      <td className="py-3.5">
                        <Badge variant={statusVariant[entry.status]}>
                          {entry.status.charAt(0).toUpperCase() + entry.status.slice(1)}
                        </Badge>
                      </td>
                      <td className="py-3.5 text-right">
                        <a
                          href={entry.invoice_url}
                          className="inline-flex items-center gap-1 text-body-sm text-text-secondary hover:text-text-primary transition-colors"
                        >
                          <FileText className="h-4 w-4" />
                          View
                        </a>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="py-12 text-center">
              <Receipt className="h-12 w-12 text-text-muted/30 mx-auto mb-3" />
              <p className="text-body-md text-text-muted">No payment history yet</p>
              <p className="text-body-sm text-text-muted/60 mt-1">
                Your invoices will appear here once you start a paid plan.
              </p>
            </div>
          )}
        </CardContent>
      </Card>
    </motion.div>
  );
}

function BillingPortalSection() {
  const [loading, setLoading] = useState(false);

  const handleManageBilling = async () => {
    setLoading(true);
    await new Promise((r) => setTimeout(r, 1000));
    setLoading(false);
  };

  return (
    <motion.div variants={fadeIn} initial="hidden" animate="visible">
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Lock className="h-5 w-5 text-text-muted" />
            <CardTitle>Billing Portal</CardTitle>
          </div>
        </CardHeader>
        <CardContent>
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div>
              <p className="text-body-md text-text-primary">
                Manage your payment methods, view invoices, and update billing information
                through our secure Stripe portal.
              </p>
              <p className="text-body-sm text-text-muted mt-1">
                You will be redirected to Stripe to complete any changes.
              </p>
            </div>
            <Button
              variant="secondary"
              onClick={handleManageBilling}
              className="shrink-0"
            >
              <ExternalLink className="h-4 w-4" />
              {loading ? "Redirecting..." : "Manage Billing"}
            </Button>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}

export default function BillingPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-display-sm text-text-primary">Billing</h1>
        <p className="text-body-md text-text-muted mt-1">
          Manage your subscription, usage, and payment history
        </p>
      </div>

      <div className="space-y-6">
        <CurrentPlanSection />
        <UsageSection />
        <PlansSection />
        <PaymentHistorySection />
        <BillingPortalSection />
      </div>
    </div>
  );
}
