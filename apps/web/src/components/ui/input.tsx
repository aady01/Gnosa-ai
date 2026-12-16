import * as React from "react";
import { Input as InputPrimitive } from "@base-ui/react/input";
import { cn } from "cn";

function Input({ className, type, ...props }: React.ComponentProps<"input">) {
  return (
    <InputPrimitive
      type={type}
      data-slot="input"
      className={cn(
        "h-11 w-full min-w-0 rounded-none border-2 border-foreground bg-[#eafcff] px-3 py-2 font-mono text-sm text-foreground transition-shadow outline-none placeholder:text-[#0b4f59] focus-visible:shadow-[4px_4px_0_#111] focus-visible:outline-none disabled:pointer-events-none disabled:cursor-not-allowed disabled:opacity-50 aria-invalid:border-[#9f0d22] aria-invalid:bg-[#ffe4d9] file:mr-3 file:inline-flex file:h-8 file:cursor-pointer file:items-center file:border-2 file:border-foreground file:bg-foreground file:px-3 file:font-mono file:text-[10px] file:font-medium file:tracking-[0.1em] file:text-[#22d3e6] file:uppercase hover:file:bg-[#ff5a1f] hover:file:text-foreground",
        className,
      )}
      {...props}
    />
  );
}

export { Input };
