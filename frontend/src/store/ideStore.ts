import { create } from 'zustand';

export const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
export const WS_URL = API_BASE.replace(/^http/, 'ws') + '/ws/ide';

export type Provider = 'openai' | 'anthropic' | 'google' | 'deepseek' | 'groq' | 'ollama';
export type RoutingStrategy = 'fixed' | 'cost_optimized' | 'latency_optimized' | 'quality_optimized' | 'round_robin' | 'failover';

export interface SkillDefinition {
  id: string;
  title: string;
  purpose: string;
  command: string;
  primary_agent: string;
  default_prompt: string;
  workflow_steps: string[];
  content: string;
  file_path: string;
}

export type AgentRunStatus = 'IDLE' | 'RUNNING' | 'COMPLETED' | 'FAILED';

export interface FileNode {
  name: string;
  path: string;
  full_path?: string;
  is_directory: boolean;
  size?: number;
  children?: FileNode[];
}

export interface EditorTab {
  path: string;
  title: string;
  content: string;
  language: string;
  isDirty?: boolean;
}

export interface TodoItem {
  id: string;
  description: string;
  status: 'PENDING' | 'IN_PROGRESS' | 'COMPLETED' | 'FAILED';
  assigned_agent?: string;
  result_notes?: string;
}

export interface AgentLog {
  id: string;
  timestamp: string;
  agent: string;
  message: string;
  type: 'info' | 'warning' | 'error' | 'success';
  status?: string;
  stepId?: string;
  model?: string;
  latencyMs?: number;
  toolResults?: { tool: string; output: string }[];
}

export interface ApprovalRequest {
  approval_id: string;
  task_id: string;
  action_type: string;
  description: string;
  metadata?: Record<string, any>;
}

export interface ExtensionItem {
  id: string;
  name: string;
  version: string;
  description: string;
  author: string;
  installed: boolean;
}

/** Per-agent model override â€“ sent to the API and ModelRouter */
export interface AgentModelOverride {
  provider: Provider;
  model: string;
}

/** Live telemetry for a single agent, populated via WebSocket router:metric events */
export interface AgentRouterMetrics {
  model: string;
  provider: Provider;
  latency_ms: number;
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
  estimated_cost_usd: number;
  last_updated: string;
}

/** Aggregated OmniRoute telemetry summary */
export interface RouterMetricsSummary {
  total_requests: number;
  total_prompt_tokens: number;
  total_completion_tokens: number;
  total_tokens: number;
  total_estimated_cost_usd: number;
  avg_latency_ms: number;
  total_failovers: number;
  success_rate: number;
  requests_by_provider: Record<string, number>;
  requests_by_agent: Record<string, number>;
}

interface IDEState {
  activeView: 'explorer' | 'search' | 'git' | 'skills' | 'chat' | 'dashboard' | 'graph' | 'extensions' | 'settings';
  setActiveView: (view: IDEState['activeView']) => void;

  // Skills Playbooks (from skills/*.md)
  skills: SkillDefinition[];
  fetchSkills: () => Promise<void>;

  // Live Subagent Execution Status (driven by WebSocket events)
  activeAgentStatus: Record<string, AgentRunStatus>;
  setAgentStatus: (agentName: string, status: AgentRunStatus) => void;
  resetAgentStatuses: () => void;

  // Local Machine Active Project Path
  activeWorkspacePath: string;
  setActiveWorkspacePath: (path: string) => void;
  resetWorkspace: (newPath: string, tree?: FileNode[]) => void;
  fetchWorkspaceInfo: () => Promise<void>;

  // â”€â”€ OmniRoute ModelRouter Settings â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
  selectedProvider: Provider;
  selectedModel: string;
  routingStrategy: RoutingStrategy;
  // API keys
  omniRouteApiKey: string;
  openaiApiKey: string;
  anthropicApiKey: string;
  googleApiKey: string;
  deepseekApiKey: string;
  groqApiKey: string;
  ollamaBaseUrl: string;
  // Per-agent model overrides  { agentName -> {provider, model} }
  agentModelOverrides: Record<string, AgentModelOverride>;

  setSelectedProvider: (provider: Provider) => void;
  setSelectedModel: (model: string) => void;
  setRoutingStrategy: (strategy: RoutingStrategy) => void;
  setOmniRouteApiKey: (key: string) => void;
  setOpenaiApiKey: (key: string) => void;
  setAnthropicApiKey: (key: string) => void;
  setGoogleApiKey: (key: string) => void;
  setDeepseekApiKey: (key: string) => void;
  setGroqApiKey: (key: string) => void;
  setOllamaBaseUrl: (url: string) => void;
  setAgentModelOverride: (agentName: string, override: AgentModelOverride | null) => void;
  replaceAgentModelOverrides: (overrides: Record<string, AgentModelOverride>) => void;
  fetchSettings: () => Promise<void>;

  // â”€â”€ OmniRoute Telemetry â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
  agentRouterMetrics: Record<string, AgentRouterMetrics>;
  routerMetricsSummary: RouterMetricsSummary | null;
  recordRouterMetric: (metric: any) => void;
  updateRouterMetricsSummary: (summary: RouterMetricsSummary) => void;

  // File System & Tabs
  fileTree: FileNode[];
  setFileTree: (tree: FileNode[]) => void;
  openTabs: EditorTab[];
  activeTabPath: string | null;
  openFile: (path: string, content: string) => void;
  closeTab: (path: string) => void;
  setActiveTab: (path: string) => void;
  updateTabContent: (path: string, content: string) => void;

  // Terminal & Working Directory
  currentTerminalCwd: string;
  setCurrentTerminalCwd: (cwd: string) => void;
  terminalLogs: string[];
  appendTerminalLog: (log: string) => void;

  // Telemetry & Metrics (legacy, kept for backward compat)
  promptTokens: number;
  completionTokens: number;
  estimatedCost: number;
  toolLatencies: Record<string, number>;
  addTokens: (prompt: number, completion: number, cost: number) => void;
  updateTelemetryState: (tel: Partial<IDEState>) => void;

  // Logs
  agentLogs: AgentLog[];
  appendAgentLog: (log: AgentLog) => void;

  // Task & Todo State
  currentTaskId: string | null;
  setCurrentTaskId: (id: string | null) => void;
  todoItems: TodoItem[];
  setTodoItems: (items: TodoItem[]) => void;
  updateTodoStatus: (id: string, status: TodoItem['status']) => void;

  // HITL Approval Gate
  pendingApproval: ApprovalRequest | null;
  setPendingApproval: (approval: ApprovalRequest | null) => void;

  // Extensions
  extensions: ExtensionItem[];
  toggleExtension: (id: string) => void;

  // Bottom Panel Tab
  bottomPanelTab: 'terminal' | 'problems' | 'todo' | 'logs' | 'diff';
  setBottomPanelTab: (tab: IDEState['bottomPanelTab']) => void;

  // Active Git Diff
  activeDiff: { oldPath: string; newPath: string; oldContent: string; newContent: string } | null;
  setActiveDiff: (diff: IDEState['activeDiff']) => void;
}

export const useIDEStore = create<IDEState>((set, get) => ({
  activeView: 'explorer',
  setActiveView: (view) => set({ activeView: view }),

  skills: [],
  fetchSkills: async () => {
    try {
      const res = await fetch(`${API_BASE}/api/skills`);
      if (res.ok) {
        const data = await res.json();
        if (Array.isArray(data.skills)) {
          set({ skills: data.skills });
        }
      }
    } catch (e) {
      console.error('Failed to fetch skills:', e);
    }
  },

  activeAgentStatus: {},
  setAgentStatus: (agentName, status) =>
    set((state) => ({
      activeAgentStatus: { ...state.activeAgentStatus, [agentName]: status },
    })),
  resetAgentStatuses: () => set({ activeAgentStatus: {} }),

  activeWorkspacePath: '',
  setActiveWorkspacePath: (path) => set({ activeWorkspacePath: path, currentTerminalCwd: path }),

  resetWorkspace: (newPath, tree) =>
    set({
      activeWorkspacePath: newPath,
      currentTerminalCwd: newPath,
      fileTree: tree || [],
      openTabs: [],
      activeTabPath: null,
      activeDiff: null,
      // Clear stale session/agent state when switching projects
      agentLogs: [],
      todoItems: [],
      currentTaskId: null,
      activeAgentStatus: {},
      pendingApproval: null,
      terminalLogs: [
        `[Switched workspace to: ${newPath}]`,
        `[Terminal ready]`,
      ],
    }),

  fetchWorkspaceInfo: async () => {
    try {
      const res = await fetch('http://localhost:8000/api/workspace/info');
      if (res.ok) {
        const data = await res.json();
        if (data.workspace_path) {
          set({ activeWorkspacePath: data.workspace_path, currentTerminalCwd: data.workspace_path });
        }
        if (data.telemetry) {
          set({
            promptTokens: data.telemetry.prompt_tokens || 0,
            completionTokens: data.telemetry.completion_tokens || 0,
            estimatedCost: data.telemetry.estimated_cost || 0.0,
            toolLatencies: data.telemetry.tool_latencies || { pytest: 0.0, ast_search: 0.0, git_diff: 0.0, linter: 0.0 },
          });
        }
      }
    } catch (e) {
      console.error('Failed to fetch workspace info:', e);
    }
  },

  // ── Provider & ModelRouter state (Google Gemini default) ──────────────────
  selectedProvider: 'google',
  selectedModel: 'gemini-3.8-flash',
  routingStrategy: 'fixed',
  omniRouteApiKey: '',
  openaiApiKey: '',
  anthropicApiKey: '',
  googleApiKey: '',
  deepseekApiKey: '',
  groqApiKey: '',
  ollamaBaseUrl: 'http://localhost:11434',
  agentModelOverrides: {},

  setSelectedProvider: (provider) => set({ selectedProvider: provider }),
  setSelectedModel: (model) => set({ selectedModel: model }),
  setRoutingStrategy: (strategy) => set({ routingStrategy: strategy }),
  setOmniRouteApiKey: (key) => set({ omniRouteApiKey: key }),
  setOpenaiApiKey: (key) => set({ openaiApiKey: key }),
  setAnthropicApiKey: (key) => set({ anthropicApiKey: key }),
  setGoogleApiKey: (key) => set({ googleApiKey: key }),
  setDeepseekApiKey: (key) => set({ deepseekApiKey: key }),
  setGroqApiKey: (key) => set({ groqApiKey: key }),
  setOllamaBaseUrl: (url) => set({ ollamaBaseUrl: url }),

  setAgentModelOverride: (agentName, override) =>
    set((state) => {
      const next = { ...state.agentModelOverrides };
      if (override === null) {
        delete next[agentName];
      } else {
        next[agentName] = override;
      }
      return { agentModelOverrides: next };
    }),

  replaceAgentModelOverrides: (overrides) => set({ agentModelOverrides: { ...overrides } }),

  fetchSettings: async () => {
    try {
      const [settingsRes, routerRes] = await Promise.all([
        fetch('http://localhost:8000/api/settings'),
        fetch('http://localhost:8000/api/router/settings'),
      ]);
      if (settingsRes.ok) {
        const data = await settingsRes.json();
        if (data.settings) {
          const s = data.settings;
          set({
            selectedProvider: s.model_provider || 'google',
            selectedModel: s.llm_model || 'gemini-3.8-flash',
            routingStrategy: s.routing_strategy || 'fixed',
            ollamaBaseUrl: s.ollama_base_url || 'http://localhost:11434',
          });
        }
      }
      if (routerRes.ok) {
        const rd = await routerRes.json();
        if (rd.agent_overrides) {
          set({ agentModelOverrides: rd.agent_overrides });
        }
      }
    } catch (e) {
      console.error('Failed to fetch settings:', e);
    }
  },

  // â”€â”€ OmniRoute telemetry â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
  agentRouterMetrics: {},
  routerMetricsSummary: null,

  recordRouterMetric: (metric: any) =>
    set((state) => ({
      agentRouterMetrics: {
        ...state.agentRouterMetrics,
        [metric.agent_name]: {
          model: metric.model,
          provider: metric.provider,
          latency_ms: metric.latency_ms,
          prompt_tokens: metric.prompt_tokens,
          completion_tokens: metric.completion_tokens,
          total_tokens: metric.total_tokens,
          estimated_cost_usd: metric.estimated_cost_usd,
          last_updated: metric.timestamp,
        } as AgentRouterMetrics,
      },
      // Mirror into legacy totals
      promptTokens: state.promptTokens + (metric.prompt_tokens || 0),
      completionTokens: state.completionTokens + (metric.completion_tokens || 0),
      estimatedCost: state.estimatedCost + (metric.estimated_cost_usd || 0),
    })),

  updateRouterMetricsSummary: (summary) => set({ routerMetricsSummary: summary }),

  fileTree: [],
  setFileTree: (tree) => set({ fileTree: tree }),

  openTabs: [
    {
      path: 'README.md',
      title: 'README.md',
      content: '# DeepCode Studio\n\nAutonomous AI Native IDE powered by LangGraph Deep Agents.',
      language: 'markdown',
    },
  ],
  activeTabPath: 'README.md',

  openFile: (path, content) =>
    set((state) => {
      const ext = path.split('.').pop() || '';
      const langMap: Record<string, string> = {
        ts: 'typescript',
        tsx: 'typescript',
        js: 'javascript',
        py: 'python',
        json: 'json',
        md: 'markdown',
        css: 'css',
        html: 'html',
      };
      const language = langMap[ext] || 'plaintext';
      const title = path.split('/').pop() || path;

      const exists = state.openTabs.find((t) => t.path === path);
      if (exists) {
        return { activeTabPath: path };
      }
      return {
        openTabs: [...state.openTabs, { path, title, content, language }],
        activeTabPath: path,
      };
    }),

  closeTab: (path) =>
    set((state) => {
      const newTabs = state.openTabs.filter((t) => t.path !== path);
      const newActive = state.activeTabPath === path ? (newTabs[0]?.path || null) : state.activeTabPath;
      return { openTabs: newTabs, activeTabPath: newActive };
    }),

  setActiveTab: (path) => set({ activeTabPath: path }),

  updateTabContent: (path, content) =>
    set((state) => ({
      openTabs: state.openTabs.map((t) => (t.path === path ? { ...t, content, isDirty: true } : t)),
    })),

  currentTerminalCwd: '',
  setCurrentTerminalCwd: (cwd) => set({ currentTerminalCwd: cwd }),

  terminalLogs: [
    '[DeepCode Studio Interactive Terminal initialized.]',
    '[Connected to Local Machine Execution Engine.]',
  ],
  appendTerminalLog: (log) => set((state) => ({ terminalLogs: [...state.terminalLogs, log] })),

  promptTokens: 0,
  completionTokens: 0,
  estimatedCost: 0.0,
  toolLatencies: { pytest: 0.0, ast_search: 0.0, git_diff: 0.0, linter: 0.0 },
  addTokens: (prompt, completion, cost) =>
    set((state) => ({
      promptTokens: state.promptTokens + prompt,
      completionTokens: state.completionTokens + completion,
      estimatedCost: state.estimatedCost + cost,
    })),

  updateTelemetryState: (tel) => set((state) => ({ ...state, ...tel })),

  agentLogs: [],
  appendAgentLog: (log) => set((state) => ({ agentLogs: [...state.agentLogs, log] })),

  currentTaskId: null,
  setCurrentTaskId: (id) => set({ currentTaskId: id }),

  todoItems: [],
  setTodoItems: (items) => set({ todoItems: items }),

  updateTodoStatus: (id, status) =>
    set((state) => ({
      todoItems: state.todoItems.map((item) => (item.id === id ? { ...item, status } : item)),
    })),

  pendingApproval: null,
  setPendingApproval: (approval) => set({ pendingApproval: approval }),

  extensions: [
    { id: 'python-lsp', name: 'Python Language Server', version: '2.1.0', description: 'IntelliSense & Autocomplete for Python', author: 'DeepCode', installed: true },
    { id: 'prettier', name: 'Prettier Formatter', version: '3.0.0', description: 'Opinionated code formatter', author: 'Prettier Team', installed: true },
    { id: 'docker-tools', name: 'Docker Container Extension', version: '1.4.2', description: 'Manage Docker containers inside IDE', author: 'Docker Inc.', installed: true },
    { id: 'mcp-hub', name: 'MCP Server Hub', version: '1.0.0', description: 'Model Context Protocol connector registry', author: 'DeepCode AI', installed: true },
  ],

  toggleExtension: (id) =>
    set((state) => ({
      extensions: state.extensions.map((ext) => (ext.id === id ? { ...ext, installed: !ext.installed } : ext)),
    })),

  bottomPanelTab: 'terminal',
  setBottomPanelTab: (tab) => set({ bottomPanelTab: tab }),

  activeDiff: null,
  setActiveDiff: (diff) => set({ activeDiff: diff }),
}));
