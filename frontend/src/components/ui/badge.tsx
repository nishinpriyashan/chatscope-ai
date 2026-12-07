import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/utils/cn";

const badgeVariants = cva(
  "inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium border",
  {
    variants: {
      variant: {
        default: "bg-[#7C5CFC]/15 text-[#B4A2FF] border-[#7C5CFC]/30",
        secondary: "bg-[#21B8FF]/15 text-[#7DD8FF] border-[#21B8FF]/30",
        success: "bg-[#22C55E]/15 text-[#4ADE80] border-[#22C55E]/30",
        warning: "bg-[#F59E0B]/15 text-[#FBBF24] border-[#F59E0B]/30",
        danger: "bg-[#EF4444]/15 text-[#F87171] border-[#EF4444]/30",
        neutral: "bg-slate-800/80 text-slate-300 border-slate-700/70",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />;
}
