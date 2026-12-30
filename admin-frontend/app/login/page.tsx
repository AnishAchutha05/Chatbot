"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import {
  EyeIcon,
  EyeOffIcon,
  Loader2Icon,
  LockKeyholeIcon,
  ShieldCheckIcon,
  TriangleAlertIcon,
} from "lucide-react";

import { PixelCloudHero, PixelLogo, PixelStar } from "@/components/brand/pixel-logo";
import { AdminSplash } from "@/components/layout/admin-splash";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAdminAuth } from "@/features/auth/admin-auth-provider";
import { ApiError } from "@/lib/api/client";

export default function AdminLoginPage() {
  const router = useRouter();
  const { status, login } = useAdminAuth();

  const [username, setUsername] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [showPassword, setShowPassword] = React.useState(false);
  const [submitting, setSubmitting] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  React.useEffect(() => {
    if (status === "authenticated") {
      router.replace("/dashboard");
    }
  }, [status, router]);

  if (status !== "unauthenticated") {
    return (
      <AdminSplash
        label={status === "authenticated" ? "Opening the admin console…" : "Preparing sign in…"}
      />
    );
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting) return;

    const normalizedUsername = username.trim();
    if (!normalizedUsername) {
      setError("Enter your admin username to continue.");
      return;
    }
    if (!password) {
      setError("Enter your admin password to continue.");
      return;
    }

    setSubmitting(true);
    setError(null);
    try {
      await login(normalizedUsername, password);
      router.replace("/dashboard");
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.status === 401) {
          setError("Incorrect admin username or password.");
        } else if (err.status === 429) {
          setError("Too many sign-in attempts. Wait a minute and try again.");
        } else {
          setError(err.detail || "Could not sign in. Please try again.");
        }
      } else {
        setError("Could not reach the private admin backend. Confirm it is running and try again.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="flex min-h-svh items-center justify-center px-4 py-5 sm:px-6">
      <div className="grid w-full max-w-4xl overflow-hidden rounded-[1.5rem] border-[1.5px] border-black bg-white shadow-[5px_5px_0_0_rgba(64,62,61,0.85)] lg:grid-cols-[1.05fr_1fr]">
        <section className="hidden flex-col justify-between bg-charcoal p-7 text-white lg:flex xl:p-8">
          <div>
            <div className="flex items-center gap-3">
              <PixelLogo />
              <div className="leading-tight">
                <p className="font-display text-xl">Admin Portal</p>
                <p className="text-[0.68rem] font-medium tracking-[0.18em] text-white/55 uppercase">
                  Private Console
                </p>
              </div>
            </div>
            <h1 className="mt-6 font-display text-[2.1rem] leading-tight">
              Academic records,
              <br />
              <span className="relative inline-block">
                <span className="relative z-10 text-accent">under control.</span>
              </span>
            </h1>
            <p className="mt-3 max-w-sm text-sm leading-relaxed text-white/65">
              Manage students, subjects, attendance, assignments, syllabus documents and
              password reset requests from one local, private workspace.
            </p>
          </div>
          <div className="relative mt-6">
            <PixelCloudHero className="w-44 opacity-90" />
            <p className="mt-4 flex items-start gap-2 text-xs leading-relaxed text-white/55">
              <ShieldCheckIcon className="mt-0.5 size-4 shrink-0 text-accent" aria-hidden="true" />
              Separate admin sessions, CSRF-protected requests and audited actions. Not exposed
              through the public Student Portal.
            </p>
          </div>
        </section>

        <section className="p-5 sm:p-7">
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2.5 lg:hidden">
              <PixelLogo tone="dark" />
              <div className="leading-tight">
                <p className="font-display text-lg">Admin Portal</p>
                <p className="text-[0.65rem] font-medium tracking-[0.16em] text-muted-foreground uppercase">
                  Private Console
                </p>
              </div>
            </div>
            <span className="inline-flex items-center gap-1.5 rounded-full border border-black/15 bg-cream px-3 py-1 text-[0.68rem] font-semibold tracking-wide text-muted-foreground uppercase">
              <LockKeyholeIcon className="size-3" aria-hidden="true" />
              Admin sign in
            </span>
          </div>

          <h2 className="font-display text-[1.65rem] leading-tight text-foreground">
            Welcome back, <span className="highlight-word">administrator</span>
          </h2>
          <p className="mt-1.5 text-sm leading-relaxed text-muted-foreground">
            Sign in with your locally provisioned admin credentials.
          </p>

          <form onSubmit={handleSubmit} className="mt-4 space-y-3" noValidate>
            {error && (
              <div
                role="alert"
                className="flex items-start gap-2.5 rounded-xl border border-terracotta/30 bg-terracotta-soft px-3.5 py-3 text-sm text-terracotta"
              >
                <TriangleAlertIcon className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
                <span>{error}</span>
              </div>
            )}

            <div className="space-y-1.5">
              <Label htmlFor="admin-username">Username</Label>
              <Input
                id="admin-username"
                name="username"
                autoComplete="username"
                autoCapitalize="none"
                spellCheck={false}
                value={username}
                onChange={(event) => {
                  setUsername(event.target.value);
                  if (error) setError(null);
                }}
                placeholder="admin"
                maxLength={100}
                disabled={submitting}
                aria-invalid={error ? true : undefined}
              />
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="admin-password">Password</Label>
              <div className="relative">
                <Input
                  id="admin-password"
                  name="password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  value={password}
                  onChange={(event) => {
                    setPassword(event.target.value);
                    if (error) setError(null);
                  }}
                  placeholder="Enter admin password"
                  maxLength={128}
                  disabled={submitting}
                  className="pr-11"
                  aria-invalid={error ? true : undefined}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((value) => !value)}
                  className="absolute top-1/2 right-1.5 flex size-8 -translate-y-1/2 items-center justify-center rounded-lg text-muted-foreground transition-colors hover:bg-cream hover:text-foreground focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-foreground"
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  tabIndex={-1}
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
                <Loader2Icon className="size-4 animate-spin" aria-hidden="true" />
              ) : (
                <LockKeyholeIcon className="size-4" aria-hidden="true" />
              )}
              {submitting ? "Signing in…" : "Sign in to Admin Portal"}
            </Button>
          </form>

          <p className="mt-4 flex items-start gap-2 text-xs leading-relaxed text-muted-foreground">
            <PixelStar className="mt-0.5 size-3.5 shrink-0 text-accent" />
            Admin accounts are created locally with the backend provisioning CLI. There is no
            public admin registration.
          </p>
        </section>
      </div>
    </main>
  );
}
