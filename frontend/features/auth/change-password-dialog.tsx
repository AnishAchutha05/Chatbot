"use client";

import * as React from "react";
import {
  CheckIcon,
  EyeIcon,
  EyeOffIcon,
  KeyRoundIcon,
  Loader2Icon,
  ShieldCheckIcon,
  TriangleAlertIcon,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ApiError } from "@/lib/api/client";
import { errorMessage } from "@/lib/format";
import { submitPasswordResetRequest } from "@/services/api/auth";

const PASSWORD_HINT =
  "At least 12 characters with uppercase, lowercase, number and symbol.";

function validatePasswordPolicy(password: string): string | null {
  if (!password) return "Enter a new password.";
  if (password.length < 12) return "Password must be at least 12 characters long.";
  if (password.length > 128) return "Password must be at most 128 characters long.";
  if (!/[a-z]/.test(password)) return "Password must include a lowercase letter.";
  if (!/[A-Z]/.test(password)) return "Password must include an uppercase letter.";
  if (!/\d/.test(password)) return "Password must include a number.";
  if (!/[^A-Za-z0-9]/.test(password)) return "Password must include a symbol.";
  return null;
}

function VisibilityToggle({
  visible,
  onToggle,
  labelShow,
  labelHide,
}: {
  visible: boolean;
  onToggle: () => void;
  labelShow: string;
  labelHide: string;
}) {
  return (
    <button
      type="button"
      onClick={onToggle}
      aria-label={visible ? labelHide : labelShow}
      aria-pressed={visible}
      className="absolute top-1/2 right-1.5 flex size-8 -translate-y-1/2 items-center justify-center rounded-lg text-muted-foreground transition-colors hover:bg-cream hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
    >
      {visible ? (
        <EyeOffIcon className="size-4" aria-hidden="true" />
      ) : (
        <EyeIcon className="size-4" aria-hidden="true" />
      )}
    </button>
  );
}

export function ChangePasswordDialog({
  onClose,
  initialUsn,
}: {
  onClose: () => void;
  initialUsn?: string;
}) {
  const [usn, setUsn] = React.useState(() => initialUsn?.trim() ?? "");
  const [newPassword, setNewPassword] = React.useState("");
  const [confirmPassword, setConfirmPassword] = React.useState("");
  const [showNewPassword, setShowNewPassword] = React.useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = React.useState(false);
  const [submitting, setSubmitting] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const [successMessage, setSuccessMessage] = React.useState<string | null>(null);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting) return;
    setError(null);

    const normalizedUsn = usn.trim();
    if (!normalizedUsn) {
      setError("Enter your USN.");
      return;
    }
    if (!newPassword) {
      setError("Enter a new password.");
      return;
    }
    if (!confirmPassword) {
      setError("Confirm your new password.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setError("The passwords do not match.");
      return;
    }
    const policyError = validatePasswordPolicy(newPassword);
    if (policyError) {
      setError(policyError);
      return;
    }

    setSubmitting(true);
    try {
      const response = await submitPasswordResetRequest({
        usn: normalizedUsn,
        new_password: newPassword,
      });
      setNewPassword("");
      setConfirmPassword("");
      setShowNewPassword(false);
      setShowConfirmPassword(false);
      setSuccessMessage(
        response.message ||
          "Your password change request has been submitted and is awaiting administrator approval.",
      );
    } catch (err) {
      if (err instanceof ApiError && err.status === 429) {
        setError("Too many password change requests. Please wait a moment and try again.");
      } else {
        setError(errorMessage(err));
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Dialog
      open
      onOpenChange={(nextOpen) => {
        if (!nextOpen && !submitting) onClose();
      }}
    >
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <span className="flex size-9 shrink-0 items-center justify-center rounded-xl border-[1.5px] border-black bg-accent">
              <KeyRoundIcon className="size-4" aria-hidden="true" />
            </span>
            Change your password
          </DialogTitle>
          <DialogDescription>
            Submit a password change request for administrator review. Your current password
            stays active until an administrator approves it.
          </DialogDescription>
        </DialogHeader>

        {successMessage ? (
          <div className="space-y-4">
            <div
              role="status"
              className="flex items-start gap-2.5 rounded-xl border-[1.5px] border-black/15 bg-sage/25 px-3.5 py-3 text-sm text-foreground"
            >
              <span className="mt-0.5 flex size-5 shrink-0 items-center justify-center rounded-full border border-black bg-accent">
                <CheckIcon className="size-3" aria-hidden="true" />
              </span>
              <div className="space-y-1">
                <p className="font-semibold">Request submitted</p>
                <p className="leading-relaxed text-muted-foreground">{successMessage}</p>
              </div>
            </div>
            <DialogFooter>
              <Button type="button" onClick={onClose}>
                Close
              </Button>
            </DialogFooter>
          </div>
        ) : (
          <form onSubmit={handleSubmit} noValidate className="space-y-4">
            {error && (
              <div
                role="alert"
                className="flex items-start gap-2.5 rounded-xl border-[1.5px] border-terracotta/40 bg-terracotta-soft px-3.5 py-3 text-sm text-terracotta"
              >
                <TriangleAlertIcon className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
                <span>{error}</span>
              </div>
            )}

            <div className="space-y-1.5">
              <Label htmlFor="change-password-usn" className="text-sm font-semibold text-foreground">
                USN
              </Label>
              <Input
                id="change-password-usn"
                name="usn"
                type="text"
                inputMode="text"
                autoComplete="username"
                autoCapitalize="characters"
                spellCheck={false}
                maxLength={50}
                placeholder="e.g. 1AB21CS001"
                value={usn}
                onChange={(event) => {
                  setUsn(event.target.value);
                  if (error) setError(null);
                }}
                disabled={submitting}
                aria-invalid={Boolean(error) || undefined}
                className="uppercase placeholder:normal-case"
              />
            </div>

            <div className="space-y-1.5">
              <Label
                htmlFor="change-password-new"
                className="text-sm font-semibold text-foreground"
              >
                New Password
              </Label>
              <div className="relative">
                <Input
                  id="change-password-new"
                  name="new_password"
                  type={showNewPassword ? "text" : "password"}
                  autoComplete="new-password"
                  maxLength={128}
                  placeholder="Enter a strong new password"
                  value={newPassword}
                  onChange={(event) => {
                    setNewPassword(event.target.value);
                    if (error) setError(null);
                  }}
                  disabled={submitting}
                  aria-invalid={Boolean(error) || undefined}
                  className="pr-12"
                />
                <VisibilityToggle
                  visible={showNewPassword}
                  onToggle={() => setShowNewPassword((value) => !value)}
                  labelShow="Show new password"
                  labelHide="Hide new password"
                />
              </div>
              <p className="text-xs text-muted-foreground">{PASSWORD_HINT}</p>
            </div>

            <div className="space-y-1.5">
              <Label
                htmlFor="change-password-confirm"
                className="text-sm font-semibold text-foreground"
              >
                Confirm New Password
              </Label>
              <div className="relative">
                <Input
                  id="change-password-confirm"
                  name="confirm_password"
                  type={showConfirmPassword ? "text" : "password"}
                  autoComplete="new-password"
                  maxLength={128}
                  placeholder="Re-enter your new password"
                  value={confirmPassword}
                  onChange={(event) => {
                    setConfirmPassword(event.target.value);
                    if (error) setError(null);
                  }}
                  disabled={submitting}
                  aria-invalid={Boolean(error) || undefined}
                  className="pr-12"
                />
                <VisibilityToggle
                  visible={showConfirmPassword}
                  onToggle={() => setShowConfirmPassword((value) => !value)}
                  labelShow="Show confirmation password"
                  labelHide="Hide confirmation password"
                />
              </div>
            </div>

            <div className="rounded-xl border border-black/10 bg-ivory/70 px-3 py-2.5 text-xs leading-relaxed text-muted-foreground">
              <p className="flex items-start gap-2">
                <ShieldCheckIcon className="mt-0.5 size-3.5 shrink-0" aria-hidden="true" />
                <span>
                  Your proposed password is stored only as a secure Argon2id hash. An
                  administrator reviews the request but never sees the password.
                </span>
              </p>
            </div>

            <DialogFooter>
              <Button
                type="button"
                variant="outline"
                onClick={onClose}
                disabled={submitting}
              >
                Cancel
              </Button>
              <Button type="submit" disabled={submitting}>
                {submitting ? (
                  <>
                    <Loader2Icon className="size-4 animate-spin" aria-hidden="true" />
                    Submitting…
                  </>
                ) : (
                  "Submit Request"
                )}
              </Button>
            </DialogFooter>
          </form>
        )}
      </DialogContent>
    </Dialog>
  );
}
