export type ProviderId = "openai" | "gemini" | "anthropic" | "openrouter";

export type ValidationStatus =
  | "unconfigured"
  | "validating"
  | "valid"
  | "invalid";

export interface ProviderDefinition {
  id: ProviderId;
  name: string;
  description: string;
  accent: string;
}

export interface ProviderConfig {
  id: ProviderId;
  apiKey: string; // mock-only; never persisted
  status: ValidationStatus;
  error?: string;
  selectedModel: string | null;
  validatedAt?: string;
}

export type MessageRole = "user" | "assistant";

export interface MessageSource {
  title: string;
  url: string;
  snippet?: string | null;
  source_type?: string | null;
  category?: string | null;
  question?: string | null;
  source?: string | null;
}

export interface Message {
  id: string;
  role: MessageRole;
  content: string;
  createdAt: string;
  sources?: MessageSource[];
  isStreaming?: boolean;
}

export interface Conversation {
  id: string;
  title: string;
  createdAt: string;
  updatedAt: string;
  messages: Message[];
  providerId: ProviderId;
  model: string | null;
}

export interface TavilyConfig {
  apiKey: string; // memory only
  status: ValidationStatus;
  error?: string;
  validatedAt?: string;
}

export interface ChatState {
  conversations: Conversation[];
  activeConversationId: string | null;
  providerConfigs: Record<ProviderId, ProviderConfig>;
  activeProviderId: ProviderId;
  tavilyConfig: TavilyConfig;
  sidebarOpen: boolean;
  settingsOpen: boolean;
  isGenerating: boolean;
}
