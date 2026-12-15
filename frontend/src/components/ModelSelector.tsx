"use client";

import { ChevronDown, Lock, Check } from "lucide-react";
import type { ProviderConfig } from "@/lib/types";
import { cn } from "@/lib/utils";

interface ModelSelectorProps {
  config: ProviderConfig;
  models: string[];
  onSelectModel: (model: string) => void;
}

export function ModelSelector({ config, models, onSelectModel }: ModelSelectorProps) {
  const locked = config.status !== "valid";
  const hasModels = models.length > 0;

  return (
    <div className="space-y-3">
      <label className="block">
        <span className="mb-2 block text-sm font-medium text-white/80">Model</span>
        <div className="relative">
          <select
            value={config.selectedModel ?? ""}
            onChange={(e) => onSelectModel(e.target.value)}
            disabled={locked}
            className={cn(
              "w-full appearance-none rounded-xl border px-4 py-3.5 pr-11 text-sm transition",
              locked
                ? "cursor-not-allowed border-[#3C4043] bg-[#1E1F20] text-white/35"
                : "border-[#3C4043] bg-[#282A2C] text-white hover:border-white/20 focus:border-[#FF0090]/50 focus:ring-2 focus:ring-[#FF0090]/15"
            )}
          >
            {locked ? (
              <option value="">Save an API key to see models</option>
            ) : !hasModels ? (
              <option value="">No models loaded (validate key to load)</option>
            ) : (
              <>
                <option value="" disabled>
                  Select a model
                </option>
                {models.map((model) => (
                  <option key={model} value={model} className="bg-[#2d3132] text-white">
                    {model}
                  </option>
                ))}
              </>
            )}
          </select>
          <ChevronDown
            size={17}
            className={cn(
              "pointer-events-none absolute right-4 top-1/2 -translate-y-1/2",
              locked ? "text-white/25" : "text-white/60"
            )}
          />
        </div>
      </label>

      {locked ? (
        <div className="flex items-center gap-2 rounded-xl border border-white/[0.06] bg-[#1E1F20] px-3 py-3 text-sm text-white/45">
          <Lock size={15} className="text-white/35" />
          <span>Model selection is locked until an API key is saved/validated.</span>
        </div>
      ) : (
        <div className="space-y-2">
          <p className="text-xs text-white/45">
            {hasModels ? "Models loaded from backend." : "Validate your API key to load available models from the backend."}
          </p>
          {hasModels && (
            <div className="flex flex-wrap gap-2">
              {models.slice(0, 12).map((model) => {
                const selected = config.selectedModel === model;
                return (
                  <button
                    key={model}
                    type="button"
                    onClick={() => onSelectModel(model)}
                    className={cn(
                      "inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs transition",
                      selected
                        ? "border-[#FF0090]/40 bg-[#FF0090]/10 text-[#ff9fd2]"
                        : "border-[#3C4043] bg-[#1E1F20] text-white/65 hover:border-white/20 hover:text-white"
                    )}
                  >
                    {selected && <Check size={12} />}
                    {model}
                  </button>
                );
              })}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
