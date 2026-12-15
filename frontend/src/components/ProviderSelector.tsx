"use client";

import { CheckCircle2, AlertCircle, Circle, Loader2 } from "lucide-react";
import type { ProviderConfig, ProviderDefinition, ProviderId } from "@/lib/types";
import { cn } from "@/lib/utils";

interface ProviderSelectorProps {
  providers: ProviderDefinition[];
  selectedProviderId: ProviderId;
  activeProviderId: ProviderId;
  providerConfigs: Record<ProviderId, ProviderConfig>;
  onSelect: (id: ProviderId) => void;
}

function StatusIcon({ status }: { status: ProviderConfig["status"] }) {
  if (status === "valid") return <CheckCircle2 size={14} className="text-[#4ADE80]" />;
  if (status === "invalid") return <AlertCircle size={14} className="text-[#FF6B7A]" />;
  if (status === "validating") return <Loader2 size={14} className="animate-spin text-[#D4A853]" />;
  return <Circle size={14} className="text-white/25" />;
}

function statusLabel(status: ProviderConfig["status"]) {
  switch (status) {
    case "valid":
      return "Validated";
    case "invalid":
      return "Validation failed";
    case "validating":
      return "Validating...";
    default:
      return "Not configured";
  }
}

export function ProviderSelector({
  providers,
  selectedProviderId,
  activeProviderId,
  providerConfigs,
  onSelect,
}: ProviderSelectorProps) {
  return (
    <div className="space-y-2">
      {providers.map((provider) => {
        const config = providerConfigs[provider.id];
        const selected = provider.id === selectedProviderId;
        const active = provider.id === activeProviderId;
        return (
          <button
            key={provider.id}
            type="button"
            onClick={() => onSelect(provider.id)}
            className={cn(
              "w-full rounded-2xl border px-4 py-3 text-left transition",
              selected
                ? "border-[#FF0090]/40 bg-[#FF0090]/[0.08] shadow-[inset_0_0_0_1px_rgba(255,0,144,0.15)]"
                : "border-[#3C4043] bg-[#1E1F20] hover:border-white/20 hover:bg-[#282A2C]"
            )}
          >
            <div className="flex items-start justify-between gap-3">
              <div className="flex min-w-0 items-start gap-3">
                <span
                  className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl text-xs font-bold"
                  style={{
                    backgroundColor: `${provider.accent}22`,
                    color: provider.accent,
                    boxShadow: `inset 0 0 0 1px ${provider.accent}44`,
                  }}
                >
                  {provider.name.slice(0, 1)}
                </span>
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <p className="truncate text-sm font-medium text-white/92">{provider.name}</p>
                    {active && (
                      <span className="rounded-full bg-[#FF0090]/15 px-2 py-0.5 text-[10px] font-medium text-[#ff7ac8]">
                        Active
                      </span>
                    )}
                  </div>
                  <p className="mt-0.5 line-clamp-2 text-xs leading-relaxed text-white/45">
                    {provider.description}
                  </p>
                </div>
              </div>
              <div className="mt-1 shrink-0" title={statusLabel(config.status)}>
                <StatusIcon status={config.status} />
              </div>
            </div>
            <div className="mt-3 flex items-center gap-2 pl-12">
              <span
                className={cn(
                  "text-[11px]",
                  config.status === "valid"
                    ? "text-[#4ADE80]"
                    : config.status === "invalid"
                    ? "text-[#FF8A95]"
                    : config.status === "validating"
                    ? "text-[#EBCB7A]"
                    : "text-white/35"
                )}
              >
                {statusLabel(config.status)}
              </span>
              {config.selectedModel && config.status === "valid" && (
                <>
                  <span className="text-white/20">•</span>
                  <span className="truncate text-[11px] text-white/45">{config.selectedModel}</span>
                </>
              )}
            </div>
          </button>
        );
      })}
    </div>
  );
}
