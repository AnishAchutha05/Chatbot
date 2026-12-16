"use client";

import { X, Shield, KeyRound, Cpu, Globe, Eye, EyeOff, CheckCircle2, AlertCircle, Info } from "lucide-react";
import { useEffect, useState } from "react";
import { PROVIDERS } from "@/lib/mock-data";
import type { ProviderConfig, ProviderId, TavilyConfig } from "@/lib/types";
import { cn } from "@/lib/utils";
import { ProviderSelector } from "./ProviderSelector";
import { ApiKeyInput } from "./ApiKeyInput";
import { ModelSelector } from "./ModelSelector";
import { ShineBorder } from "@/components/ui/shine-border";

interface SettingsModalProps {
  open: boolean;
  onClose: () => void;
  providerConfigs: Record<ProviderId, ProviderConfig>;
  activeProviderId: ProviderId;
  onActiveProviderChange: (id: ProviderId) => void;
  onUpdateProviderConfig: (id: ProviderId, patch: Partial<ProviderConfig>) => void;
  onValidateApiKey: (providerId: ProviderId) => void | Promise<void>;
  tavilyConfig: TavilyConfig;
  onUpdateTavilyConfig: (patch: Partial<TavilyConfig>) => void;
  onSaveTavilyKey: () => void | Promise<void>;
  providerModels: Record<ProviderId, string[]>;
  onLoadModels: (providerId: ProviderId) => void | Promise<void>;
}

export function SettingsModal({
  open,
  onClose,
  providerConfigs,
  activeProviderId,
  onActiveProviderChange,
  onUpdateProviderConfig,
  onValidateApiKey,
  tavilyConfig,
  onUpdateTavilyConfig,
  onSaveTavilyKey,
  providerModels,
  onLoadModels,
}: SettingsModalProps) {
  const [showTavilyKey, setShowTavilyKey] = useState(false);
  const [selectedProviderId, setSelectedProviderId] = useState<ProviderId>(activeProviderId);

  useEffect(() => {
    if (open) setSelectedProviderId(activeProviderId);
  }, [open, activeProviderId]);

  useEffect(() => {
    if (!open) return;
    const cfg = providerConfigs[selectedProviderId];
    const models = providerModels[selectedProviderId] || [];
    if (cfg.status === "valid" && models.length === 0) {
      void onLoadModels(selectedProviderId);
    }
  }, [open, selectedProviderId, providerConfigs, providerModels, onLoadModels]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;

  const config = providerConfigs[selectedProviderId];
  const provider = PROVIDERS.find((p) => p.id === selectedProviderId)!;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div
        className="absolute inset-0 bg-black/55 backdrop-blur-sm"
        onClick={onClose}
        aria-hidden="true"
      />
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Settings"
        className="relative z-10 flex max-h-[90vh] w-full max-w-5xl flex-col overflow-hidden rounded-3xl border border-[#3C4043] bg-[#1E1F20] shadow-2xl"
      >
        <ShineBorder
          borderWidth={1.5}
          duration={10}
          shineColor={["#FF0090", "#D4A853", "#FF0090"]}
        />
        {/* Header */}
        <div className="flex items-start justify-between gap-4 border-b border-[#3C4043] px-6 py-5">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#ff7ac8]">
              Workspace settings
            </p>
            <h2 className="mt-2 text-2xl font-semibold tracking-tight text-white">
              Providers & Models
            </h2>
            <p className="mt-1 text-sm text-white/55">
              Configure provider access and choose the model used for new messages.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-xl p-2 text-white/60 transition hover:bg-[#333537] hover:text-white"
            aria-label="Close settings"
          >
            <X size={20} />
          </button>
        </div>

        <div className="flex min-h-0 flex-1 flex-col overflow-y-auto md:flex-row md:overflow-hidden">
          {/* Left: providers */}
          <div className="min-h-0 overflow-y-auto border-b border-[#3C4043] p-5 md:w-[320px] md:shrink-0 md:border-b-0 md:border-r">
            <div className="mb-3 flex items-center gap-2">
              <Shield size={15} className="text-[#FF0090]" />
              <h3 className="text-sm font-medium text-white/90">Providers</h3>
            </div>
            <ProviderSelector
              providers={PROVIDERS}
              selectedProviderId={selectedProviderId}
              activeProviderId={activeProviderId}
              providerConfigs={providerConfigs}
              onSelect={setSelectedProviderId}
            />
            <p className="mt-4 text-xs leading-relaxed text-white/40">
              Provider keys are validated and saved on the backend for this workspace (encrypted at rest). The raw key is not stored in browser local storage.
            </p>
          </div>

          {/* Right: config */}
          <div className="min-w-0 flex-1 overflow-y-auto p-6">
            <div className="mx-auto max-w-2xl space-y-8">
              <div>
                <div className="flex items-center gap-2">
                  <KeyRound size={16} className="text-[#FF0090]" />
                  <h3 className="text-base font-semibold text-white">
                    {provider.name} API key
                  </h3>
                </div>
                <p className="mt-1 text-sm text-white/55">
                  Add your key to enable model selection for this provider.
                </p>
                <div className="mt-4">
                  <ApiKeyInput
                    providerName={provider.name}
                    config={config}
                    onChange={(apiKey) =>
                      onUpdateProviderConfig(selectedProviderId, {
                        apiKey,
                        status: "unconfigured",
                        error: undefined,
                        validatedAt: undefined,
                        selectedModel: null,
                      })
                    }
                    onValidate={() => onValidateApiKey(selectedProviderId)}
                  />
                </div>
              </div>

              <div className="border-t border-[#3C4043] pt-6">
                <div className="flex items-center gap-2">
                  <Cpu size={16} className="text-[#D4A853]" />
                  <h3 className="text-base font-semibold text-white">Model selection</h3>
                </div>
                <p className="mt-1 text-sm text-white/55">
                  Available after a key is saved. The selected model will be used for this provider.
                </p>
                <div className="mt-4">
                  <ModelSelector
                    config={config}
                    models={providerModels[selectedProviderId] || []}
                    onSelectModel={(model) =>
                      onUpdateProviderConfig(selectedProviderId, { selectedModel: model })
                    }
                  />
                </div>
              </div>

              <div className="border-t border-[#3C4043] pt-6">
                <div className="flex items-center gap-2">
                  <Globe size={16} className="text-[#4ADE80]" />
                  <h3 className="text-base font-semibold text-white">Web search (Tavily)</h3>
                </div>
                <p className="mt-1 text-sm text-white/55">
                  Configure Tavily to enable real web search. This is independent from LLM provider keys.
                </p>

                <div className="mt-4 space-y-3">
                  <label className="block">
                    <span className="mb-2 block text-sm font-medium text-white/80">Tavily API key</span>
                    <div className="relative">
                      <input
                        type={showTavilyKey ? "text" : "password"}
                        value={tavilyConfig.apiKey}
                        onChange={(e) =>
                          onUpdateTavilyConfig({
                            apiKey: e.target.value,
                            status: "unconfigured",
                            error: undefined,
                            validatedAt: undefined,
                          })
                        }
                        placeholder="Enter your Tavily API key"
                        autoComplete="off"
                        spellCheck={false}
                        className={cn(
                          "w-full rounded-xl border bg-[#282A2C] px-4 py-3.5 pr-12 text-sm text-white placeholder:text-white/30 transition",
                          "focus:border-[#FF0090]/50 focus:ring-2 focus:ring-[#FF0090]/15",
                          tavilyConfig.status === "valid"
                            ? "border-[#4ADE80]/35"
                            : tavilyConfig.status === "invalid"
                            ? "border-[#FF6B7A]/35"
                            : "border-[#3C4043]"
                        )}
                      />
                      <button
                        type="button"
                        onClick={() => setShowTavilyKey((v) => !v)}
                        className="absolute right-3 top-1/2 -translate-y-1/2 rounded-md p-1.5 text-white/45 transition hover:bg-[#333537] hover:text-white"
                        aria-label={showTavilyKey ? "Hide Tavily API key" : "Show Tavily API key"}
                      >
                        {showTavilyKey ? <EyeOff size={17} /> : <Eye size={17} />}
                      </button>
                    </div>
                  </label>

                  <div className="flex flex-wrap items-center gap-3">
                    <button
                      type="button"
                      onClick={onSaveTavilyKey}
                      disabled={tavilyConfig.apiKey.trim().length === 0 || tavilyConfig.status === "validating"}
                      className={cn(
                        "inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium transition",
                        tavilyConfig.apiKey.trim().length === 0 || tavilyConfig.status === "validating"
                          ? "cursor-not-allowed bg-white/10 text-white/35"
                          : "bg-[#FF0090] text-white hover:bg-[#ff1fa0] shadow-glow-sm"
                      )}
                    >
                      {tavilyConfig.status === "validating" ? "Validating..." : tavilyConfig.status === "valid" ? "Replace key" : "Validate & save"}
                    </button>

                    <div className="min-h-[20px]">
                      {tavilyConfig.status === "unconfigured" && (
                        <p className="flex items-center gap-2 text-sm text-white/45">
                          <Info size={15} className="text-white/35" />
                          Not configured. Add a Tavily key to validate and enable web search. (You can also do this via workspace Settings; .env is optional fallback.)
                        </p>
                      )}
                      {tavilyConfig.status === "validating" && (
                        <p className="flex items-center gap-2 text-sm text-[#EBCB7A]">
                          <Info size={15} />
                          Validating Tavily key...
                        </p>
                      )}
                      {tavilyConfig.status === "valid" && (
                        <p className="flex items-center gap-2 text-sm text-[#4ADE80]">
                          <CheckCircle2 size={15} />
                          {tavilyConfig.apiKey.trim().length === 0
                            ? "Tavily key saved on server. Enter a new key to replace it."
                            : "Tavily key validated and saved. Web search can be enabled per message."}
                        </p>
                      )}
                      {tavilyConfig.status === "invalid" && (
                        <p className="flex items-center gap-2 text-sm text-[#FF8A95]">
                          <AlertCircle size={15} />
                          {tavilyConfig.error || "Validation failed."}
                        </p>
                      )}
                    </div>
                  </div>

                  <p className="text-xs text-white/40">
                    The Web Search toggle in chat controls per-request use. Tavily configuration controls availability.
                  </p>
                </div>
              </div>

              <div className="border-t border-[#3C4043] pt-6">
                <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-[#3C4043] bg-[#282A2C] p-4">
                  <div>
                    <p className="text-sm font-medium text-white/90">Active provider for chat</p>
                    <p className="mt-1 text-sm text-white/50">
                      New messages will use the active provider and its selected model.
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => onActiveProviderChange(selectedProviderId)}
                    disabled={config.status !== "valid" || !config.selectedModel}
                    className={cn(
                      "rounded-xl px-4 py-2.5 text-sm font-medium transition",
                      config.status === "valid" && config.selectedModel
                        ? "bg-[#FF0090] text-white hover:bg-[#ff1fa0] shadow-glow-sm"
                        : "cursor-not-allowed bg-white/10 text-white/35"
                    )}
                  >
                    {activeProviderId === selectedProviderId ? "Currently active" : "Use this provider"}
                  </button>
                </div>
                {activeProviderId === selectedProviderId && config.status === "valid" && config.selectedModel && (
                  <p className="mt-3 text-xs text-[#4ADE80]">
                    Active: {provider.name} · {config.selectedModel}
                  </p>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
