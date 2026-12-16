"use client";

import { Eye, EyeOff, Loader2, CheckCircle2, AlertCircle, Info } from "lucide-react";
import { useState } from "react";
import type { ProviderConfig } from "@/lib/types";
import { cn } from "@/lib/utils";

interface ApiKeyInputProps {
  providerName: string;
  config: ProviderConfig;
  onChange: (value: string) => void;
  onValidate: () => void;
}

export function ApiKeyInput({
  providerName,
  config,
  onChange,
  onValidate,
}: ApiKeyInputProps) {
  const [showKey, setShowKey] = useState(false);

  const isValidating = config.status === "validating";
  const isValid = config.status === "valid";
  const isInvalid = config.status === "invalid";

  return (
    <div className="space-y-3">
      <label className="block">
        <span className="mb-2 block text-sm font-medium text-white/80">
          API key
        </span>
        <div className="relative">
          <input
            type={showKey ? "text" : "password"}
            value={config.apiKey}
            onChange={(e) => onChange(e.target.value)}
            placeholder={`Enter your ${providerName} API key`}
            autoComplete="off"
            spellCheck={false}
            className={cn(
              "w-full rounded-xl border bg-[#282A2C] px-4 py-3.5 pr-12 text-sm text-white placeholder:text-white/30 transition",
              "focus:border-[#FF0090]/50 focus:ring-2 focus:ring-[#FF0090]/15",
              isValid
                ? "border-[#4ADE80]/35"
                : isInvalid
                ? "border-[#FF6B7A]/35"
                : "border-[#3C4043]"
            )}
          />
          <button
            type="button"
            onClick={() => setShowKey((v) => !v)}
            className="absolute right-3 top-1/2 -translate-y-1/2 rounded-md p-1.5 text-white/45 transition hover:bg-[#333537] hover:text-white"
            aria-label={showKey ? "Hide API key" : "Show API key"}
            title={showKey ? "Hide API key" : "Show API key"}
          >
            {showKey ? <EyeOff size={17} /> : <Eye size={17} />}
          </button>
        </div>
      </label>

      <div className="flex flex-wrap items-center gap-3">
        <button
          type="button"
          onClick={onValidate}
          disabled={isValidating || config.apiKey.trim().length === 0}
          className={cn(
            "inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium transition",
            isValidating || config.apiKey.trim().length === 0
              ? "cursor-not-allowed bg-white/10 text-white/35"
              : "bg-[#FF0090] text-white hover:bg-[#ff1fa0] shadow-glow-sm"
          )}
        >
          {isValidating && <Loader2 size={15} className="animate-spin" />}
          {isValidating ? "Validating..." : isValid ? "Replace key" : "Validate & save"}
        </button>

        <div className="min-h-[20px]">
          {config.status === "unconfigured" && (
            <p className="flex items-center gap-2 text-sm text-white/45">
              <Info size={15} className="text-white/35" />
              Not configured. Enter a key to validate and save it.
            </p>
          )}
          {isValidating && (
            <p className="flex items-center gap-2 text-sm text-[#EBCB7A]">
              <Loader2 size={15} className="animate-spin" />
              Validating key...
            </p>
          )}
          {isValid && (
            <p className="flex items-center gap-2 text-sm text-[#4ADE80]">
              <CheckCircle2 size={15} />
              {config.apiKey.trim().length === 0
                ? "Key saved on server. Enter a new key to replace it."
                : "Key validated and saved. You can now select a model."}
            </p>
          )}
          {isInvalid && (
            <p className="flex items-center gap-2 text-sm text-[#FF8A95]">
              <AlertCircle size={15} />
              {config.error || "Validation failed."}
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
