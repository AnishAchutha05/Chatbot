import { Button as ButtonPrimitive } from "@base-ui/react/button"
import { cva, type VariantProps } from "class-variance-authority"
import { cn } from "cn"

const buttonVariants = cva(
  "group/button inline-flex shrink-0 items-center justify-center gap-1.5 rounded-xl border-[1.5px] border-black bg-clip-padding text-sm font-semibold whitespace-nowrap transition-all outline-none select-none focus-visible:ring-3 focus-visible:ring-ring/70 focus-visible:ring-offset-2 focus-visible:ring-offset-background active:not-aria-[haspopup]:translate-x-[1px] active:not-aria-[haspopup]:translate-y-[1px] disabled:pointer-events-none disabled:opacity-50 aria-invalid:border-destructive [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*='size-'])]:size-4",
  {
    variants: {
      variant: {
        default:
          "bg-accent text-foreground shadow-[2px_2px_0_0_#000] hover:bg-[#ffe14d] active:not-aria-[haspopup]:shadow-[1px_1px_0_0_#000]",
        ink: "bg-charcoal text-white shadow-[2px_2px_0_0_rgba(64,62,61,0.55)] hover:bg-charcoal-soft active:not-aria-[haspopup]:shadow-[1px_1px_0_0_rgba(64,62,61,0.55)]",
        outline:
          "border-black bg-white text-foreground shadow-[2px_2px_0_0_rgba(64,62,61,0.16)] hover:bg-ivory active:not-aria-[haspopup]:shadow-[1px_1px_0_0_rgba(64,62,61,0.16)]",
        secondary:
          "border-black/15 bg-cream text-foreground hover:bg-cream-deep",
        ghost:
          "border-transparent bg-transparent text-foreground hover:bg-foreground/5 aria-expanded:bg-foreground/5",
        destructive:
          "border-terracotta/40 bg-terracotta-soft text-terracotta hover:bg-terracotta/15 focus-visible:ring-terracotta/40",
        link: "border-transparent bg-transparent text-foreground underline-offset-4 shadow-none hover:underline",
      },
      size: {
        default: "h-10 gap-1.5 px-4 has-data-[icon=inline-end]:pr-3.5 has-data-[icon=inline-start]:pl-3.5",
        xs: "h-7 gap-1 rounded-lg px-2.5 text-xs [&_svg:not([class*='size-'])]:size-3",
        sm: "h-8 gap-1.5 rounded-lg px-3 text-[0.8rem] [&_svg:not([class*='size-'])]:size-3.5",
        lg: "h-11 gap-2 px-5 text-[0.95rem]",
        icon: "size-10",
        "icon-xs": "size-6 rounded-lg [&_svg:not([class*='size-'])]:size-3",
        "icon-sm": "size-8 rounded-lg [&_svg:not([class*='size-'])]:size-4",
        "icon-lg": "size-11 [&_svg:not([class*='size-'])]:size-5",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  }
)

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
  )
}

export { Button, buttonVariants }
