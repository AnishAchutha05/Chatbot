"use client";

import { BookOpenIcon, CommandIcon, KeyRoundIcon, MessageSquareTextIcon } from "lucide-react";

import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";

const HELP_SECTIONS = [
  {
    icon: MessageSquareTextIcon,
    title: "Ask the Assistant",
    body: "Ask about your attendance, upcoming assignments, academic details or syllabus topics. The assistant only reads your own records.",
  },
  {
    icon: BookOpenIcon,
    title: "Browse your records",
    body: "Dashboard, Attendance, Assignments, Syllabus and Profile show the live data published by your academic office.",
  },
  {
    icon: KeyRoundIcon,
    title: "Accounts & passwords",
    body: "There is no self-service registration. Use Change Password on the login page to submit a password-change request for administrator approval.",
  },
];

export function HelpDialog({
  open,
  onOpenChange,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <p className="eyebrow">Portal guide</p>
          <DialogTitle>How to use your student portal</DialogTitle>
          <DialogDescription>
            A few shortcuts and notes to help you move around quickly.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-3">
          {HELP_SECTIONS.map((section) => (
            <div
              key={section.title}
              className="flex gap-3 rounded-xl border border-black/15 bg-ivory/70 p-3"
            >
              <span className="mt-0.5 flex size-8 shrink-0 items-center justify-center rounded-lg border border-black bg-white">
                <section.icon className="size-4" aria-hidden="true" />
              </span>
              <div>
                <p className="font-semibold">{section.title}</p>
                <p className="mt-0.5 text-sm leading-relaxed text-muted-foreground">
                  {section.body}
                </p>
              </div>
            </div>
          ))}
        </div>

        <div className="rounded-xl border border-black/15 bg-cream/60 p-3.5">
          <p className="mb-2 flex items-center gap-1.5 text-xs font-semibold tracking-wide uppercase text-muted-foreground">
            <CommandIcon className="size-3.5" aria-hidden="true" />
            Keyboard shortcuts
          </p>
          <dl className="grid gap-2 text-sm sm:grid-cols-2">
            <div className="flex items-center justify-between gap-3">
              <dt>Send chat message</dt>
              <dd>
                <kbd className="rounded-md border border-black/30 bg-white px-1.5 py-0.5 text-xs font-semibold">
                  Enter
                </kbd>
              </dd>
            </div>
            <div className="flex items-center justify-between gap-3">
              <dt>New line in chat</dt>
              <dd>
                <kbd className="rounded-md border border-black/30 bg-white px-1.5 py-0.5 text-xs font-semibold">
                  Shift + Enter
                </kbd>
              </dd>
            </div>
            <div className="flex items-center justify-between gap-3">
              <dt>Close a dialog</dt>
              <dd>
                <kbd className="rounded-md border border-black/30 bg-white px-1.5 py-0.5 text-xs font-semibold">
                  Esc
                </kbd>
              </dd>
            </div>
            <div className="flex items-center justify-between gap-3">
              <dt>Toggle sidebar</dt>
              <dd>
                <kbd className="rounded-md border border-black/30 bg-white px-1.5 py-0.5 text-xs font-semibold">
                  Ctrl / ⌘ + B
                </kbd>
              </dd>
            </div>
          </dl>
        </div>
      </DialogContent>
    </Dialog>
  );
}
