"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import {
  ArrowRightIcon,
  EyeIcon,
  EyeOffIcon,
  KeyRoundIcon,
  Loader2Icon,
  LockKeyholeIcon,
  ShieldCheckIcon,
  SparklesIcon,
  TriangleAlertIcon,
} from "lucide-react";

import { AuthSplash } from "@/components/layout/auth-splash";
import { PixelCloudHero, PixelLogo, PixelStar } from "@/components/brand/pixel-logo";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ChangePasswordDialog } from "@/features/auth/change-password-dialog";
import { useAuth } from "@/features/auth/auth-provider";
import { ApiError } from "@/lib/api/client";
import { errorMessage } from "@/lib/format";

export default function LoginPage() {
  const router = useRouter();
  const { status, login } = useAuth();

  const [usn, setUsn] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [showPassword, setShowPassword] = React.useState(false);
  const [submitting, setSubmitting] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const [changePasswordOpen, setChangePasswordOpen] = React.useState(false);

  React.useEffect(() => {
    if (status === "authenticated") {
      router.replace("/assistant");
    }
  }, [status, router]);

  if (status !== "unauthenticated") {
    return (
      <AuthSplash
        label={status === "authenticated" ? "Taking you to your assistant…" : "Preparing sign in…"}
      />
    );
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting) return;

    const normalizedUsn = usn.trim();
    if (!normalizedUsn) {
      setError("Enter your USN to continue.");
      return;
    }
    if (!password) {
      setError("Enter your password to continue.");
      return;
    }

    setSubmitting(true);
    setError(null);
    try {
      await login(normalizedUsn, password);
      router.replace("/assistant");
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.status === 401) {
          setError("Invalid USN or password. Please check your details and try again.");
        } else if (err.status === 429) {
          setError("Too many sign-in attempts. Please wait a moment and try again.");
        } else {
          setError(errorMessage(err));
        }
      } else {
        setError(errorMessage(err));
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <>
    <main className="relative z-10 grid min-h-svh lg:grid-cols-[1.05fr_0.95fr]">
      {/* Editorial welcome panel */}
      <section className="relative hidden flex-col justify-between px-10 py-5 lg:flex xl:px-16 xl:py-6">
        <div className="flex items-center gap-3">
          <PixelLogo />
          <div className="leading-tight">
            <p className="font-display text-lg text-foreground">Student Academic Assistant</p>
            <p className="text-[0.68rem] font-semibold tracking-[0.18em] text-muted-foreground uppercase">
              Student Portal
            </p>
          </div>
        </div>

        <div className="max-w-xl py-2">
          <p className="eyebrow flex items-center gap-2">
            <PixelStar className="size-3.5 text-foreground" />
            Your academic companion
          </p>
          <h1 className="mt-2.5 font-display text-[2.35rem] leading-[1.06] text-foreground xl:text-[2.75rem]">
            Study smarter.
            <br />
            Ask anything about
            <br />
            <span className="highlight-word">your semester.</span>
          </h1>
          <p className="mt-3 max-w-md text-[0.92rem] leading-relaxed text-muted-foreground">
            Attendance, assignments, syllabus and your academic record — gathered into one calm
            workspace, with an AI assistant that only reads your own records.
          </p>

          {/* Tactile sample prompt card with pixel atmosphere */}
          <div className="tactile-card-strong relative mt-4 max-w-md p-3">
            <div className="absolute -top-3 -right-3 hidden size-9 items-center justify-center rounded-xl border-[1.5px] border-black bg-accent shadow-[2px_2px_0_0_#000] sm:flex">
              <SparklesIcon className="size-4 text-foreground" aria-hidden="true" />
            </div>
            <div className="flex items-start gap-3">
              <div className="min-w-0 flex-1">
                <p className="eyebrow">Ask the assistant</p>
                <div className="mt-1.5 rounded-xl rounded-tl-sm border border-black/15 bg-ivory px-3.5 py-2 text-sm font-medium text-foreground">
                  “How is my attendance in each subject?”
                </div>
                <p className="mt-1.5 text-[0.72rem] leading-relaxed text-muted-foreground">
                  The assistant checks your live academic records and explains them clearly —
                  with sources when it searches the syllabus.
                </p>
              </div>
              <div className="hidden w-24 shrink-0 sm:block">
                <PixelCloudHero className="w-full" />
              </div>
            </div>
          </div>
        </div>

        <p className="text-xs text-muted-foreground">
          Built for students · Private academic workspace · Local fonts & original pixel art
        </p>
      </section>

      {/* Sign-in panel */}
      <section className="flex flex-col justify-center px-5 py-5 sm:px-8 lg:border-l lg:border-black/10 lg:bg-white/45 lg:px-12 lg:backdrop-blur-[2px] lg:py-6 xl:px-20">
        <div className="mx-auto w-full max-w-md">
          <div className="mb-5 flex items-center gap-3 lg:hidden">
            <PixelLogo />
            <div className="leading-tight">
              <p className="font-display text-lg">Student Academic Assistant</p>
              <p className="text-[0.68rem] font-semibold tracking-[0.18em] text-muted-foreground uppercase">
                Student Portal
              </p>
            </div>
          </div>

          <div className="mb-4">
            <p className="eyebrow">Welcome back</p>
            <h1 className="mt-1.5 font-display text-3xl leading-tight sm:text-[2.15rem]">
              Sign in to your <span className="highlight-word">portal</span>
            </h1>
            <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
              Use the USN and password issued by your academic office.
            </p>
          </div>

          <form
            onSubmit={handleSubmit}
            noValidate
            className="tactile-card-strong space-y-3.5 p-4 sm:p-5"
          >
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
              <Label htmlFor="usn" className="text-sm font-semibold text-foreground">
                USN
              </Label>
              <Input
                id="usn"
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
              <Label htmlFor="password" className="text-sm font-semibold text-foreground">
                Password
              </Label>
              <div className="relative">
                <Input
                  id="password"
                  name="password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  maxLength={128}
                  placeholder="Enter your password"
                  value={password}
                  onChange={(event) => {
                    setPassword(event.target.value);
                    if (error) setError(null);
                  }}
                  disabled={submitting}
                  aria-invalid={Boolean(error) || undefined}
                  className="pr-12"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((value) => !value)}
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  aria-pressed={showPassword}
                  className="absolute top-1/2 right-1.5 flex size-8 -translate-y-1/2 items-center justify-center rounded-lg text-muted-foreground transition-colors hover:bg-cream hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  tabIndex={0}
                >
                  {showPassword ? (
                    <EyeOffIcon className="size-4" aria-hidden="true" />
                  ) : (
                    <EyeIcon className="size-4" aria-hidden="true" />
                  )}
                </button>
              </div>
            </div>

            <Button type="submit" size="lg" className="w-full" disabled={submitting}>
              {submitting ? (
                <>
                  <Loader2Icon className="size-4 animate-spin" aria-hidden="true" />
                  Signing in…
                </>
              ) : (
                <>
                  Sign in
                  <ArrowRightIcon className="size-4" aria-hidden="true" />
                </>
              )}
            </Button>

            <Button
              type="button"
              variant="outline"
              size="lg"
              className="w-full"
              onClick={() => setChangePasswordOpen(true)}
              disabled={submitting}
            >
              <KeyRoundIcon className="size-4" aria-hidden="true" />
              Change Password
            </Button>

            <div className="rounded-xl border border-black/10 bg-ivory/70 px-3 py-2.5 text-xs leading-relaxed text-muted-foreground">
              <p className="flex items-start gap-2">
                <LockKeyholeIcon className="mt-0.5 size-3.5 shrink-0" aria-hidden="true" />
                <span>
                  Need a new password? Use Change Password to submit a request for administrator
                  approval. Your current password stays active until it is approved.
                </span>
              </p>
            </div>
          </form>

          <p className="mt-3 flex items-center justify-center gap-1.5 text-xs text-muted-foreground">
            <ShieldCheckIcon className="size-3.5" aria-hidden="true" />
            Protected by secure cookie sessions
          </p>
        </div>
      </section>
    </main>
    {changePasswordOpen && (
      <ChangePasswordDialog
        onClose={() => setChangePasswordOpen(false)}
        initialUsn={usn}
      />
    )}
    </>
  );
}
