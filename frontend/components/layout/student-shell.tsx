"use client";

import * as React from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  ChevronDownIcon,
  CircleHelpIcon,
  LogOutIcon,
  MenuIcon,
  SparklesIcon,
  UserRoundIcon,
  XIcon,
} from "lucide-react";

import { PixelLogo } from "@/components/brand/pixel-logo";
import { HelpDialog } from "@/components/layout/help-dialog";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Button, buttonVariants } from "@/components/ui/button";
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
import { useAuth } from "@/features/auth/auth-provider";
import { cn } from "@/lib/utils";
import { initials } from "@/lib/format";
import { getPageMeta, STUDENT_NAV_ITEMS, type NavItem } from "@/lib/navigation";

function RailNavItem({ item, active }: { item: NavItem; active: boolean }) {
  const { isMobile, setOpenMobile } = useSidebar();

  return (
    <SidebarMenuItem className={isMobile ? "w-full" : "flex justify-center"}>
      <SidebarMenuButton
        render={<Link href={item.href} />}
        isActive={active}
        tooltip={isMobile ? undefined : item.title}
        aria-current={active ? "page" : undefined}
        onClick={() => {
          if (isMobile) setOpenMobile(false);
        }}
        className={cn(
          "relative flex items-center border border-transparent text-white/70 transition-colors hover:bg-white/10 hover:text-white focus-visible:ring-sidebar-ring data-active:bg-white/10 data-active:font-semibold data-active:text-white",
          isMobile
            ? "h-11 w-full justify-start gap-3 rounded-xl px-3 text-sm"
            : "size-12! justify-center rounded-2xl p-0! group-data-[collapsible=icon]:size-12!",
        )}
      >
        <item.icon className={cn("shrink-0", isMobile ? "size-5" : "size-[22px]")} aria-hidden="true" />
        {isMobile ? (
          <span>{item.title}</span>
        ) : (
          <span className="sr-only">{item.title}</span>
        )}
        {active && (
          <span
            className={cn(
              "absolute rounded-full bg-accent",
              isMobile
                ? "top-1/2 left-0 h-6 w-1 -translate-y-1/2"
                : "top-1/2 right-1.5 h-5 w-1 -translate-y-1/2",
            )}
            aria-hidden="true"
          />
        )}
      </SidebarMenuButton>
    </SidebarMenuItem>
  );
}

function StudentSidebar({ onOpenHelp }: { onOpenHelp: () => void }) {
  const pathname = usePathname();
  const { isMobile, setOpenMobile } = useSidebar();
  const { student } = useAuth();

  return (
    <Sidebar collapsible="icon" variant="floating">
      <SidebarHeader
        className={cn(
          "pt-4 pb-2",
          isMobile ? "flex-row items-center justify-between px-4" : "items-center px-2",
        )}
      >
        <Link
          href="/assistant"
          className="flex items-center gap-3 rounded-xl focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-accent"
          aria-label="Student Academic Assistant home"
          onClick={() => {
            if (isMobile) setOpenMobile(false);
          }}
        >
          <PixelLogo className="size-10 rounded-xl" />
          {isMobile && (
            <span className="leading-tight">
              <span className="block font-display text-lg text-white">Student Portal</span>
              <span className="block text-[0.68rem] font-medium tracking-[0.16em] text-white/55 uppercase">
                Academic Assistant
              </span>
            </span>
          )}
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
      </SidebarHeader>

      <SidebarContent className={isMobile ? "px-4 py-3" : "px-2 py-3"}>
        <SidebarGroup className="p-0">
          <SidebarGroupContent>
            <SidebarMenu className={isMobile ? "items-stretch gap-1.5" : "items-center gap-2.5"}>
              {STUDENT_NAV_ITEMS.map((item) => (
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

      <SidebarFooter
        className={cn(
          "mt-auto border-t border-white/10 pt-3 pb-4",
          isMobile ? "gap-1.5 px-4" : "items-center gap-2 px-2",
        )}
      >
        <SidebarMenu className={isMobile ? "items-stretch gap-1.5" : "items-center gap-2"}>
          <SidebarMenuItem className={isMobile ? "w-full" : "flex justify-center"}>
            <SidebarMenuButton
              tooltip={isMobile ? undefined : "Help & guide"}
              onClick={onOpenHelp}
              className={cn(
                "border border-transparent text-white/70 transition-colors hover:bg-white/10 hover:text-white",
                isMobile
                  ? "h-10 w-full justify-start gap-3 rounded-xl px-3 text-sm"
                  : "size-11! justify-center rounded-2xl p-0! group-data-[collapsible=icon]:size-11!",
              )}
            >
              <CircleHelpIcon className={isMobile ? "size-5" : "size-[20px]"} aria-hidden="true" />
              {isMobile && <span>Help & guide</span>}
              {!isMobile && <span className="sr-only">Help & guide</span>}
            </SidebarMenuButton>
          </SidebarMenuItem>

          <SidebarMenuItem className={isMobile ? "w-full" : "flex justify-center"}>
            <SidebarMenuButton
              render={<Link href="/profile" />}
              tooltip={isMobile ? undefined : "My Profile"}
              onClick={() => {
                if (isMobile) setOpenMobile(false);
              }}
              className={cn(
                "border border-transparent text-white/80 transition-colors hover:bg-white/10 hover:text-white",
                isMobile
                  ? "h-14 w-full justify-start gap-3 rounded-xl px-2.5"
                  : "size-12! justify-center rounded-2xl p-0! group-data-[collapsible=icon]:size-12!",
              )}
            >
              <Avatar className="size-9 border border-black after:hidden">
                <AvatarFallback className="bg-accent text-xs font-bold text-charcoal">
                  {initials(student?.name)}
                </AvatarFallback>
              </Avatar>
              {isMobile ? (
                <span className="min-w-0 leading-tight">
                  <span className="block truncate text-sm font-semibold text-white">
                    {student?.name ?? "Student"}
                  </span>
                  <span className="block truncate text-xs text-white/55">
                    {student?.usn ?? ""}
                  </span>
                </span>
              ) : (
                <span className="sr-only">My Profile</span>
              )}
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarFooter>
    </Sidebar>
  );
}

function AccountMenu({ onOpenHelp }: { onOpenHelp: () => void }) {
  const { student, logout } = useAuth();
  const router = useRouter();

  const handleLogout = async () => {
    await logout();
    router.replace("/login");
  };

  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        className="flex h-11 shrink-0 items-center gap-2.5 rounded-xl border-[1.5px] border-black bg-white py-0 pr-2 pl-1.5 shadow-[2px_2px_0_0_rgba(64,62,61,0.16)] transition-colors hover:bg-ivory focus-visible:outline-none focus-visible:ring-3 focus-visible:ring-ring/60"
        aria-label="Open account menu"
      >
        <Avatar className="size-8 border border-black after:hidden">
          <AvatarFallback className="bg-accent text-[0.7rem] font-bold text-charcoal">
            {initials(student?.name)}
          </AvatarFallback>
        </Avatar>
        <span className="hidden min-w-0 text-left leading-tight sm:block">
          <span className="block max-w-36 truncate text-sm font-semibold text-foreground">
            {student?.name ?? "Student"}
          </span>
          <span className="block text-[0.68rem] font-medium tracking-wide text-muted-foreground uppercase">
            {student?.usn ?? ""}
          </span>
        </span>
        <ChevronDownIcon className="mr-0.5 size-4 text-muted-foreground" aria-hidden="true" />
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-56">
        <DropdownMenuGroup>
          <DropdownMenuLabel className="px-2.5 py-2">
            <span className="block truncate text-sm font-semibold text-foreground">
              {student?.name ?? "Student"}
            </span>
            <span className="mt-0.5 block text-[0.68rem] font-medium tracking-wide uppercase">
              {student?.usn ?? ""}
            </span>
          </DropdownMenuLabel>
        </DropdownMenuGroup>
        <DropdownMenuSeparator />
        <DropdownMenuItem onClick={() => router.push("/profile")}>
          <UserRoundIcon aria-hidden="true" />
          My Profile
        </DropdownMenuItem>
        <DropdownMenuItem onClick={onOpenHelp}>
          <CircleHelpIcon aria-hidden="true" />
          Help & guide
        </DropdownMenuItem>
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
  const [helpOpen, setHelpOpen] = React.useState(false);
  const mainRef = React.useRef<HTMLDivElement>(null);
  const meta = getPageMeta(pathname);
  const isAssistant = pathname === "/assistant" || pathname.startsWith("/assistant/");
  const { isMobile, setOpenMobile } = useSidebar();

  React.useEffect(() => {
    mainRef.current?.scrollTo({ top: 0 });
  }, [pathname]);

  return (
    <>
      <a href="#main-content" className="skip-link">
        Skip to content
      </a>
      <StudentSidebar onOpenHelp={() => setHelpOpen(true)} />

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
              <p className="eyebrow hidden sm:block">Student Portal</p>
              <h1 className="truncate font-display text-2xl leading-tight text-foreground md:text-[1.75rem]">
                {meta.title}
              </h1>
              <p className="hidden truncate text-xs text-muted-foreground lg:block">
                {meta.description}
              </p>
            </div>
          </div>

          <div className="flex shrink-0 items-center gap-2.5">
            {!isAssistant && (
              <Link
                href="/assistant"
                className={cn(buttonVariants({ variant: "default", size: "lg" }), "hidden sm:inline-flex")}
              >
                <SparklesIcon className="size-4" aria-hidden="true" />
                Ask Assistant
              </Link>
            )}
            <AccountMenu onOpenHelp={() => setHelpOpen(true)} />
          </div>
        </header>

        <div
          ref={mainRef}
          id="main-content"
          className={cn(
            "scrollbar-soft min-h-0 flex-1 overflow-y-auto",
            isAssistant
              ? "px-3 pt-1 pb-3 md:px-5 md:pt-2 md:pb-4"
              : "px-4 pt-2 pb-6 md:px-8 md:pt-3 md:pb-8",
          )}
        >
          {children}
        </div>
      </SidebarInset>

      <HelpDialog open={helpOpen} onOpenChange={setHelpOpen} />
    </>
  );
}

export function StudentShell({ children }: { children: React.ReactNode }) {
  return (
    <SidebarProvider
      defaultOpen={false}
      open={false}
      onOpenChange={() => {}}
      className="app-rail app-shell h-svh overflow-hidden"
      style={
        {
          "--sidebar-width": "5.625rem",
          "--sidebar-width-icon": "4.5rem",
        } as React.CSSProperties
      }
    >
      <ShellFrame>{children}</ShellFrame>
    </SidebarProvider>
  );
}
