import * as React from "react"
import { Input as InputPrimitive } from "@base-ui/react/input"
import { cn } from "cn"

function Input({ className, type, ...props }: React.ComponentProps<"input">) {
  return (
    <InputPrimitive
      type={type}
      data-slot="input"
      className={cn(
        "h-11 w-full min-w-0 rounded-xl border-[1.5px] border-black bg-white px-3.5 py-2 text-base transition-all outline-none placeholder:text-muted-foreground/70 focus-visible:border-black focus-visible:ring-3 focus-visible:ring-ring/60 disabled:cursor-not-allowed disabled:bg-cream/60 disabled:opacity-60 aria-invalid:border-destructive aria-invalid:ring-3 aria-invalid:ring-destructive/20 md:text-sm",
        className
      )}
      {...props}
    />
  )
}

export { Input }
