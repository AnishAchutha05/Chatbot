import type { Conversation, ProviderConfig, ProviderDefinition, ProviderId } from "./types";

export const PROVIDERS: ProviderDefinition[] = [
  {
    id: "openai",
    name: "OpenAI",
    description: "GPT models for reasoning, coding, and general assistance.",
    accent: "#10A37F",
  },
  {
    id: "gemini",
    name: "Google Gemini",
    description: "Fast, capable Gemini models with strong multimodal foundations.",
    accent: "#4F8DF7",
  },
  {
    id: "anthropic",
    name: "Anthropic Claude",
    description: "Claude models tuned for thoughtful, reliable responses.",
    accent: "#D4A853",
  },
  {
    id: "openrouter",
    name: "OpenRouter",
    description: "Access a range of models through a single provider gateway.",
    accent: "#FF0090",
  },
];

export const PROVIDER_MODELS: Record<ProviderId, string[]> = {
  openai: ["gpt-4o", "gpt-4o-mini", "gpt-4.1", "gpt-4.1-mini", "o4-mini"],
  gemini: ["gemini-2.5-pro", "gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-pro"],
  anthropic: [
    "claude-sonnet-4-20250514",
    "claude-3-7-sonnet-latest",
    "claude-3-5-haiku-latest",
    "claude-opus-4-20250514",
  ],
  openrouter: [
    "openai/gpt-4o",
    "anthropic/claude-3.7-sonnet",
    "google/gemini-2.5-pro",
    "meta-llama/llama-3.3-70b-instruct",
  ],
};

export const DEFAULT_PROVIDER_CONFIGS: Record<ProviderId, ProviderConfig> = {
  openai: { id: "openai", apiKey: "", status: "unconfigured", selectedModel: null },
  gemini: { id: "gemini", apiKey: "", status: "unconfigured", selectedModel: null },
  anthropic: { id: "anthropic", apiKey: "", status: "unconfigured", selectedModel: null },
  openrouter: { id: "openrouter", apiKey: "", status: "unconfigured", selectedModel: null },
};

export const SUGGESTED_PROMPTS = [
  {
    title: "Summarize our plan",
    prompt: "Summarize what this chatbot project is building and its key features.",
  },
  {
    title: "Remember context",
    prompt: "What did I tell you earlier about my project stack?",
  },
  {
    title: "Search the web",
    prompt: "What are the latest updates in agentic RAG systems?",
  },
  {
    title: "Write some code",
    prompt: "Show me a Python example of a LangChain tool for storing memory.",
  },
];

// No pre-seeded mock conversations.
export const INITIAL_CONVERSATIONS: Conversation[] = [];
