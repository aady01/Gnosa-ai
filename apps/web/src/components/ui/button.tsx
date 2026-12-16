import { Button as ButtonPrimitive } from "@base-ui/react/button";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "cn";

const buttonVariants = cva(
  "group/button inline-flex shrink-0 cursor-pointer items-center justify-center gap-2 rounded-none border-2 border-foreground font-mono font-medium tracking-[0.1em] uppercase whitespace-nowrap transition-all outline-none select-none focus-visible:ring-4 focus-visible:ring-foreground/40 active:not-aria-[haspopup]:translate-x-[2px] active:not-aria-[haspopup]:translate-y-[2px] active:not-aria-[haspopup]:shadow-none disabled:pointer-events-none disabled:opacity-50 aria-invalid:border-destructive [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*='size-'])]:size-4",
  {
    variants: {
      variant: {
        default:
          "bg-foreground text-[#22d3e6] shadow-[4px_4px_0_#ff5a1f] hover:bg-[#ff5a1f] hover:text-foreground",
        outline:
          "bg-background text-foreground shadow-[3px_3px_0_#111] hover:bg-foreground hover:text-[#22d3e6]",
        secondary:
          "bg-[#ff5a1f] text-foreground shadow-[3px_3px_0_#111] hover:bg-foreground hover:text-[#22d3e6]",
        ghost:
          "border-transparent bg-transparent text-foreground shadow-none hover:border-foreground hover:bg-foreground hover:text-[#22d3e6]",
        destructive:
          "border-foreground bg-[#9f0d22] text-white shadow-[3px_3px_0_#111] hover:bg-foreground",
        link: "border-transparent bg-transparent text-foreground shadow-none underline decoration-2 underline-offset-4 hover:bg-[#ff5a1f]",
      },
      size: {
        default: "h-10 px-4 text-[11px]",
        xs: "h-7 px-2.5 text-[10px]",
        sm: "h-9 px-3 text-[10px]",
        lg: "h-12 px-5 text-xs",
        icon: "size-10",
        "icon-xs": "size-7",
        "icon-sm": "size-9",
        "icon-lg": "size-12",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  },
);

function Button({
  className,
  variant = "default",
  size = "default",
  ...props
}: ButtonPrimitive.Props & VariantProps<typeof buttonVariants>) {
  return (
    <ButtonPrimitive
      data-slot="button"
      className={cn(buttonVariants({ variant, size, className }))}
      {...props}
    />
  );
}

export { Button, buttonVariants };
