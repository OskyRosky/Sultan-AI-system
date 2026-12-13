import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-md text-[13px] font-medium transition-colors disabled:pointer-events-none disabled:opacity-50",
  {
    variants: {
      variant: {
        default: "bg-ink text-bg hover:bg-ink-2",
        outline: "border border-line-strong bg-panel-2 text-ink hover:border-muted hover:bg-line",
        ghost: "text-ink-2 hover:bg-panel-2 hover:text-ink",
        segment: "border border-line-strong text-ink-2 hover:text-ink data-[active=true]:border-ink-2 data-[active=true]:bg-line data-[active=true]:text-ink",
      },
      size: {
        default: "h-9 px-3.5",
        sm: "h-8 px-3",
      },
    },
    defaultVariants: { variant: "default", size: "default" },
  },
);

export interface ButtonProps extends React.ComponentProps<"button">, VariantProps<typeof buttonVariants> {
  asChild?: boolean;
}

export function Button({ className, variant, size, asChild = false, ...props }: ButtonProps) {
  const Comp = asChild ? Slot : "button";
  return <Comp data-slot="button" className={cn(buttonVariants({ variant, size }), className)} {...props} />;
}

export { buttonVariants };
