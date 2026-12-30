"use client";

import * as React from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  ChevronDownIcon,
  LogOutIcon,
  MenuIcon,
  ShieldCheckIcon,
  XIcon,
} from "lucide-react";

import { PixelLogo } from "@/components/brand/pixel-logo";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarHeader,
  SidebarInset,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarProvider,
  useSidebar,
} from "@/components/ui/sidebar";
import { useAdminAuth } from "@/features/auth/admin-auth-provider";
import { initials } from "@/lib/format";
import { ADMIN_NAV_ITEMS, getAdminPageMeta, type AdminNavItem } from "@/lib/navigation";
import { cn } from "@/lib/utils";

function RailNavItem({ item, active }: { item: AdminNavItem; active: boolean }) {
  const { isMobile, setOpenMobile } = useSidebar();

  return (
    <SidebarMenuItem className="w-full">
      <SidebarMenuButton
        render={<Link href={item.href} />}
        isActive={active}
        aria-current={active ? "page" : undefined}
        onClick={() => {
          if (isMobile) setOpenMobile(false);
        }}
        className={cn(
          "relative flex h-11 w-full items-center justify-start gap-3 rounded-xl border border-transparent px-3 text-sm text-white/70 transition-colors hover:bg-white/10 hover:text-white focus-visible:ring-sidebar-ring data-active:bg-white/10 data-active:font-semibold data-active:text-white",
          active && "text-white",
        )}
      >
        <item.icon className="size-[19px] shrink-0" aria-hidden="true" />
        <span className="truncate">{item.title}</span>
        {active && (
          <span
            className="absolute top-1/2 left-0 h-6 w-1 -translate-y-1/2 rounded-full bg-accent"
            aria-hidden="true"
          />
        )}
      </SidebarMenuButton>
    </SidebarMenuItem>
  );
}

function AdminSidebar() {
  const pathname = usePathname();
  const { isMobile, setOpenMobile } = useSidebar();

  return (
    <Sidebar collapsible="icon" variant="floating">
      <SidebarHeader className="px-4 pt-4 pb-2">
        <div className="flex items-center justify-between gap-2">
          <Link
            href="/dashboard"
            className="flex items-center gap-3 rounded-xl focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-accent"
            aria-label="Admin Portal dashboard"
            onClick={() => {
              if (isMobile) setOpenMobile(false);
            }}
          >
            <PixelLogo className="size-10 rounded-xl" />
            <span className="leading-tight">
              <span className="block font-display text-lg text-white">Admin Portal</span>
              <span className="flex items-center gap-1 text-[0.65rem] font-medium tracking-[0.14em] text-white/55 uppercase">
                <ShieldCheckIcon className="size-3" aria-hidden="true" />
                Private Console
              </span>
            </span>
          </Link>
          {isMobile && (
            <button
              type="button"
              onClick={() => setOpenMobile(false)}
              className="flex size-9 items-center justify-center rounded-xl border border-white/20 text-white/80 transition-colors hover:bg-white/10 hover:text-white"
              aria-label="Close navigation"
            >
              <XIcon className="size-4" aria-hidden="true" />
            </button>
          )}
        </div>
      </SidebarHeader>

      <SidebarContent className="scrollbar-soft px-3 py-3">
        <SidebarGroup className="p-0">
          <SidebarGroupContent>
            <SidebarMenu className="items-stretch gap-1.5">
              {ADMIN_NAV_ITEMS.map((item) => (
                <RailNavItem
                  key={item.href}
                  item={item}
                  active={pathname === item.href || pathname.startsWith(`${item.href}/`)}
                />
              ))}
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>

      <SidebarFooter className="mt-auto border-t border-white/10 px-3 pt-3 pb-4">
        <p className="px-2 text-[0.65rem] leading-relaxed text-white/45">
          Private administration only. Not part of the public Student Portal.
        </p>
      </SidebarFooter>
    </Sidebar>
  );
}

function AccountMenu() {
  const { admin, logout } = useAdminAuth();
  const router = useRouter();

  const handleLogout = async () => {
    await logout();
    router.replace("/login");
  };

  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        className="flex items-center gap-2.5 rounded-xl border-[1.5px] border-black bg-white py-1.5 pr-2 pl-1.5 shadow-[2px_2px_0_0_rgba(64,62,61,0.16)] transition-colors hover:bg-ivory focus-visible:outline-none focus-visible:ring-3 focus-visible:ring-ring/60"
        aria-label="Open admin account menu"
      >
        <Avatar className="size-8 border border-black after:hidden">
          <AvatarFallback className="bg-accent text-[0.7rem] font-bold text-charcoal">
            {initials(admin?.username)}
          </AvatarFallback>
        </Avatar>
        <span className="hidden min-w-0 text-left leading-tight sm:block">
          <span className="block max-w-36 truncate text-sm font-semibold text-foreground">
            {admin?.username ?? "Admin"}
          </span>
          <span className="block text-[0.68rem] font-medium tracking-wide text-muted-foreground uppercase">
            Administrator
          </span>
        </span>
        <ChevronDownIcon className="mr-0.5 size-4 text-muted-foreground" aria-hidden="true" />
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-56">
        <DropdownMenuGroup>
          <DropdownMenuLabel className="px-2.5 py-2">
            <span className="block truncate text-sm font-semibold text-foreground">
              {admin?.username ?? "Admin"}
            </span>
            <span className="mt-0.5 block text-[0.68rem] font-medium tracking-wide text-muted-foreground uppercase">
              Signed in
            </span>
          </DropdownMenuLabel>
        </DropdownMenuGroup>
        <DropdownMenuSeparator />
        <DropdownMenuItem variant="destructive" onClick={() => void handleLogout()}>
          <LogOutIcon aria-hidden="true" />
          Sign out
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

function ShellFrame({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const mainRef = React.useRef<HTMLDivElement>(null);
  const { isMobile, setOpenMobile } = useSidebar();
  const meta = getAdminPageMeta(pathname);

  React.useEffect(() => {
    mainRef.current?.scrollTo({ top: 0 });
  }, [pathname]);

  return (
    <>
      <a href="#main-content" className="skip-link">
        Skip to content
      </a>
      <AdminSidebar />

      <SidebarInset className="h-svh min-w-0 overflow-hidden bg-transparent">
        <header className="flex shrink-0 items-center justify-between gap-3 px-4 pt-4 pb-2 md:px-8 md:pt-6 md:pb-3">
          <div className="flex min-w-0 items-center gap-3">
            {isMobile && (
              <Button
                type="button"
                variant="outline"
                size="icon"
                className="shrink-0"
                onClick={() => setOpenMobile(true)}
                aria-label="Open navigation"
              >
                <MenuIcon className="size-5" aria-hidden="true" />
              </Button>
            )}
            <div className="min-w-0">
              <p className="eyebrow hidden sm:block">Admin Portal</p>
              <h1 className="truncate font-display text-2xl leading-tight text-foreground md:text-[1.75rem]">
                {meta.title}
              </h1>
              <p className="hidden truncate text-xs text-muted-foreground lg:block">
                {meta.description}
              </p>
            </div>
          </div>
          <AccountMenu />
        </header>

        <div
          ref={mainRef}
          id="main-content"
          className="scrollbar-soft min-h-0 flex-1 overflow-y-auto px-4 pt-2 pb-8 md:px-8 md:pt-3"
        >
          {children}
        </div>
      </SidebarInset>
    </>
  );
}

export function AdminShell({ children }: { children: React.ReactNode }) {
  return (
    <SidebarProvider
      defaultOpen
      open
      onOpenChange={() => {}}
      className="app-rail app-shell h-svh overflow-hidden"
      style={
        {
          "--sidebar-width": "15.5rem",
          "--sidebar-width-icon": "4.5rem",
        } as React.CSSProperties
      }
    >
      <ShellFrame>{children}</ShellFrame>
    </SidebarProvider>
  );
}
