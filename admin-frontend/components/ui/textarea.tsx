import * as React from "react"
import { cn } from "cn"

function Textarea({ className, ...props }: React.ComponentProps<"textarea">) {
  return (
    <textarea
      data-slot="textarea"
      className={cn(
        "flex min-h-20 w-full rounded-xl border-[1.5px] border-black bg-white px-3.5 py-3 text-base transition-all outline-none placeholder:text-muted-foreground/70 focus-visible:border-black focus-visible:ring-3 focus-visible:ring-ring/60 disabled:cursor-not-allowed disabled:bg-cream/60 disabled:opacity-60 aria-invalid:border-destructive aria-invalid:ring-3 aria-invalid:ring-destructive/20 md:text-sm",
        className
      )}
      {...props}
    />
  )
}

export { Textarea }
