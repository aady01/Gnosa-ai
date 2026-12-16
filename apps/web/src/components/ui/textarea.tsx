import * as React from "react";
import { cn } from "cn";

function Textarea({ className, ...props }: React.ComponentProps<"textarea">) {
  return (
    <textarea
      data-slot="textarea"
      className={cn(
        "flex min-h-32 w-full rounded-none border-2 border-foreground bg-[#eafcff] px-3 py-2.5 font-mono text-sm leading-relaxed text-foreground transition-shadow outline-none placeholder:text-[#0b4f59] focus-visible:shadow-[4px_4px_0_#111] focus-visible:outline-none disabled:cursor-not-allowed disabled:opacity-50 aria-invalid:border-[#9f0d22] aria-invalid:bg-[#ffe4d9]",
        className,
      )}
      {...props}
    />
  );
}

export { Textarea };
