"use client";

import * as React from "react";
import { motion, AnimatePresence, type TargetAndTransition } from "framer-motion";
import { cn } from "@/lib/utils";

type TooltipPosition = "top" | "bottom" | "left" | "right";

interface TooltipProps {
  content: React.ReactNode;
  position?: TooltipPosition;
  delayDuration?: number;
  children: React.ReactElement;
}

const positionStyles: Record<TooltipPosition, string> = {
  top: "bottom-full left-1/2 -translate-x-1/2 mb-2",
  bottom: "top-full left-1/2 -translate-x-1/2 mt-2",
  left: "right-full top-1/2 -translate-y-1/2 mr-2",
  right: "left-full top-1/2 -translate-y-1/2 ml-2",
};

const animationOrigin: Record<
  TooltipPosition,
  { initial: TargetAndTransition; animate: TargetAndTransition }
> = {
  top: {
    initial: { opacity: 0, y: 4, scale: 0.98 },
    animate: { opacity: 1, y: 0, scale: 1 },
  },
  bottom: {
    initial: { opacity: 0, y: -4, scale: 0.98 },
    animate: { opacity: 1, y: 0, scale: 1 },
  },
  left: {
    initial: { opacity: 0, x: 4, scale: 0.98 },
    animate: { opacity: 1, x: 0, scale: 1 },
  },
  right: {
    initial: { opacity: 0, x: -4, scale: 0.98 },
    animate: { opacity: 1, x: 0, scale: 1 },
  },
};

function Tooltip({
  content,
  position = "top",
  delayDuration = 300,
  children,
}: TooltipProps) {
  const [open, setOpen] = React.useState(false);
  const timeoutRef = React.useRef<ReturnType<typeof setTimeout> | null>(null);
  const tooltipId = React.useId();

  const show = React.useCallback(() => {
    timeoutRef.current = setTimeout(() => setOpen(true), delayDuration);
  }, [delayDuration]);

  const hide = React.useCallback(() => {
    if (timeoutRef.current) clearTimeout(timeoutRef.current);
    setOpen(false);
  }, []);

  React.useEffect(() => {
    return () => {
      if (timeoutRef.current) clearTimeout(timeoutRef.current);
    };
  }, []);

  return (
    <>
      <div
        onMouseEnter={show}
        onMouseLeave={hide}
        onFocus={show}
        onBlur={hide}
        aria-describedby={open ? tooltipId : undefined}
      >
        {children}
      </div>
      <AnimatePresence>
        {open && (
          <motion.div
            id={tooltipId}
            role="tooltip"
            className={cn(
              "absolute z-50 pointer-events-none whitespace-nowrap rounded-lg bg-surface-elevated px-3 py-1.5 text-body-sm text-text-primary border border-surface-border shadow-elevated",
              positionStyles[position]
            )}
            initial={animationOrigin[position].initial}
            animate={animationOrigin[position].animate}
            exit={{ opacity: 0, scale: 0.98 }}
            transition={{ duration: 0.15, ease: [0.4, 0, 0.2, 1] }}
          >
            {content}
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}

export { Tooltip };
export type { TooltipPosition };
