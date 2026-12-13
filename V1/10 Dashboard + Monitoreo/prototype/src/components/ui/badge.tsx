import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-md border px-2 py-0.5 text-[11.5px] font-medium leading-5 tracking-wide",
  {
    variants: {
      variant: {
        blocked: "border-blocked/40 bg-blocked-bg text-blocked",
        unverified: "border-unverified/40 bg-unverified-bg text-unverified",
        unavailable: "border-unavailable/30 bg-unavailable-bg text-unavailable",
        declared: "border-declared/40 bg-declared-bg text-declared",
        pending: "border-dashed border-pending/50 bg-pending-bg text-pending",
        rule: "border-rule/40 bg-rule-bg text-rule",
        synthetic: "border-synthetic/40 bg-transparent text-synthetic",
        neutral: "border-line-strong bg-panel-2 text-ink-2",
      },
    },
    defaultVariants: { variant: "neutral" },
  },
);

export interface BadgeProps extends React.ComponentProps<"span">, VariantProps<typeof badgeVariants> {
  asChild?: boolean;
}

export function Badge({ className, variant, asChild = false, ...props }: BadgeProps) {
  const Comp = asChild ? Slot : "span";
  return <Comp data-slot="badge" className={cn(badgeVariants({ variant }), className)} {...props} />;
}

export { badgeVariants };
