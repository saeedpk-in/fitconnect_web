import * as Dialog from "@radix-ui/react-dialog";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
import { Activity, X } from "lucide-react";
import type { ComponentProps, ReactNode } from "react";

function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

// Local shadcn/ui primitives with the FitConnect theme.
const variants = cva(
  "inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-colors disabled:opacity-50",
  {
    variants: { variant: { default: "primary", outline: "outline-btn", ghost: "ghost" } },
    defaultVariants: { variant: "default" },
  },
);
export function Button({
  className,
  variant,
  asChild = false,
  ...props
}: ComponentProps<"button"> & VariantProps<typeof variants> & { asChild?: boolean }) {
  const Component = asChild ? Slot : "button";
  return <Component className={cn(variants({ variant }), className)} {...props} />;
}

export function Modal({
  title,
  children,
  close,
  sheet = false,
}: {
  title: string;
  children: ReactNode;
  close: () => void;
  sheet?: boolean;
}) {
  return (
    <Dialog.Root
      open
      onOpenChange={(open) => {
        if (!open) close();
      }}
    >
      <Dialog.Portal>
        <Dialog.Overlay className="overlay" />
        <Dialog.Content
          className={sheet ? "sheet" : "modal"}
          aria-describedby={undefined}
          onCloseAutoFocus={(event) => {
            event.preventDefault();
            document.getElementById(sheet ? "open-menu" : "open-log")?.focus();
          }}
        >
          <div className="flex items-center justify-between gap-2">
            <Dialog.Title className={sheet ? "sr-only" : "text-xl font-semibold"}>
              {title}
            </Dialog.Title>
            <Dialog.Close className="ghost ml-auto" aria-label="Close">
              <X size={19} />
            </Dialog.Close>
          </div>
          {children}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
export function Brand() {
  return (
    <div className="brand">
      <span>
        <Activity size={23} strokeWidth={2.6} />
      </span>
      FitConnect
    </div>
  );
}
