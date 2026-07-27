import React, { useState } from 'react';
import { MessageSquare, Send, Sparkles, Bot, User, Loader2 } from 'lucide-react';
import { useIDEStore } from '../../store/ideStore';

interface ChatMessage {
  id: string;
  sender: 'user' | 'agent';
  text: string;
  timestamp: string;
}

export const AIChatPanel: React.FC = () => {
  const {
    setCurrentTaskId,
    setTodoItems,
    appendAgentLog,
    selectedProvider,
    selectedModel,
    openaiApiKey,
    anthropicApiKey,
    googleApiKey,
  } = useIDEStore();

  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: '1',
      sender: 'agent',
      text: "Hello! I am DeepCode AI. I can inspect your repository, modify source code, run tests, fix bugs, scan security vulnerabilities, and generate pull requests. How can I help you today?",
      timestamp: new Date().toLocaleTimeString(),
    },
  ]);
  const [prompt, setPrompt] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSend = async () => {
    if (!prompt.trim()) return;
    const userMsg: ChatMessage = {
      id: Date.now().toString(),
      sender: 'user',
      text: prompt,
      timestamp: new Date().toLocaleTimeString(),
    };
    setMessages((prev) => [...prev, userMsg]);
    const reqText = prompt;
    setPrompt('');
    setLoading(true);

    try {
      const headers: Record<string, string> = {
        'Content-Type': 'application/json',
        'X-Model-Provider': selectedProvider,
        'X-Model-Name': selectedModel,
      };
      if (openaiApiKey) headers['X-OpenAI-Api-Key'] = openaiApiKey;
      if (anthropicApiKey) headers['X-Anthropic-Api-Key'] = anthropicApiKey;
      if (googleApiKey) headers['X-Google-Api-Key'] = googleApiKey;

      const res = await fetch('http://localhost:8000/api/agents/task', {
        method: 'POST',
        headers,
        body: JSON.stringify({
          user_request: reqText,
          provider: selectedProvider,
          model_name: selectedModel,
          openai_api_key: openaiApiKey,
          anthropic_api_key: anthropicApiKey,
          google_api_key: googleApiKey,
        }),
      });

      if (res.ok) {
        const data = await res.json();
        setCurrentTaskId(data.task_id);
        if (data.todo) {
          setTodoItems(data.todo);
        }

        const agentMsg: ChatMessage = {
          id: (Date.now() + 1).toString(),
          sender: 'agent',
          text: `Task \`${data.task_id}\` launched using provider \`${selectedProvider}\` (${selectedModel}). Inspecting repository and running subagents...`,
          timestamp: new Date().toLocaleTimeString(),
        };
        setMessages((prev) => [...prev, agentMsg]);
        appendAgentLog({
          id: Date.now().toString(),
          timestamp: new Date().toLocaleTimeString(),
          agent: 'Planner',
          message: `Created task plan for: ${reqText}`,
          type: 'info',
        });
      }
    } catch (e: any) {
      setMessages((prev) => [
        ...prev,
        {
          id: Date.now().toString(),
          sender: 'agent',
          text: `Error contacting backend: ${e.message}`,
          timestamp: new Date().toLocaleTimeString(),
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="w-80 bg-surface border-l border-border flex flex-col h-full text-xs">
      <div className="p-3 border-b border-border flex items-center justify-between font-semibold text-textPrimary">
        <div className="flex items-center space-x-2">
          <Sparkles className="w-4 h-4 text-accent" />
          <span>DeepCode AI Assistant</span>
        </div>
        <span className="text-[10px] bg-primary/20 text-primary px-1.5 py-0.5 rounded font-mono">
          {selectedModel}
        </span>
      </div>

      <div className="flex-1 p-3 overflow-y-auto space-y-3">
        {messages.map((m) => (
          <div
            key={m.id}
            className={`flex flex-col ${m.sender === 'user' ? 'items-end' : 'items-start'}`}
          >
            <div className="flex items-center space-x-1 mb-1 text-[10px] text-textSecondary">
              {m.sender === 'user' ? (
                <>
                  <span>You</span>
                  <User className="w-3 h-3 text-primary" />
                </>
              ) : (
                <>
                  <Bot className="w-3 h-3 text-accent" />
                  <span>DeepCode AI</span>
                </>
              )}
            </div>
            <div
              className={`p-2.5 rounded-lg max-w-[90%] leading-relaxed ${
                m.sender === 'user'
                  ? 'bg-primary text-white'
                  : 'bg-panel border border-border text-textPrimary'
              }`}
            >
              {m.text}
            </div>
          </div>
        ))}
        {loading && (
          <div className="flex items-center space-x-2 text-accent p-2">
            <Loader2 className="w-4 h-4 animate-spin" />
            <span>Planner orchestrating Deep Agents ({selectedModel})...</span>
          </div>
        )}
      </div>

      <div className="p-2 border-t border-border bg-background flex items-center space-x-2">
        <input
          type="text"
          value={prompt}
          disabled={loading}
          onChange={(e) => setPrompt(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSend()}
          placeholder="Ask AI: 'Fix login bug', 'Refactor auth', 'Write tests'..."
          className="flex-1 bg-surface text-white px-2.5 py-1.5 rounded outline-none border border-border focus:border-primary text-xs"
        />
        <button
          onClick={handleSend}
          disabled={loading}
          className="p-2 bg-primary hover:bg-primary/80 text-white rounded transition"
        >
          <Send className="w-3.5 h-3.5" />
        </button>
      </div>
    </div>
  );
};
