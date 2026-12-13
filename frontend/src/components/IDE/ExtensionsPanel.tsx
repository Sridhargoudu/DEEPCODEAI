import React, { useEffect, useState } from 'react';
import { Blocks, CheckCircle2, Download, Server, Plus, Trash2, RefreshCw } from 'lucide-react';
import { useIDEStore, API_BASE } from '../../store/ideStore';

interface MCPServer {
  server_id: string;
  name?: string;
  transport: 'http' | 'sse' | 'stdio';
  url?: string;
  command?: string;
  status: string;
  tools: string[];
  description?: string;
}

export const ExtensionsPanel: React.FC = () => {
  const { extensions, toggleExtension } = useIDEStore();
  const [servers, setServers] = useState<MCPServer[]>([]);
  const [loading, setLoading] = useState(false);
  const [showAdd, setShowAdd] = useState(false);
  const [serverId, setServerId] = useState('');
  const [transport, setTransport] = useState<'http' | 'stdio'>('http');
  const [endpoint, setEndpoint] = useState('');
  const [error, setError] = useState<string | null>(null);

  const fetchServers = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/api/mcp/servers`);
      if (res.ok) {
        const data = await res.json();
        setServers(data.servers || []);
      }
    } catch (e: any) {
      setError(`Failed to load MCP servers: ${e.message}`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchServers();
  }, []);

  const handleAddServer = async () => {
    if (!serverId.trim() || !endpoint.trim()) return;
    setError(null);
    try {
      const body =
        transport === 'http'
          ? { server_id: serverId.trim(), name: serverId.trim(), transport: 'http', url: endpoint.trim() }
          : { server_id: serverId.trim(), name: serverId.trim(), transport: 'stdio', command: endpoint.trim() };

      const res = await fetch(`${API_BASE}/api/mcp/servers`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      if (res.ok) {
        setServerId('');
        setEndpoint('');
        setShowAdd(false);
        fetchServers();
      } else {
        setError(`HTTP ${res.status} registering MCP server`);
      }
    } catch (e: any) {
      setError(e.message);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await fetch(`${API_BASE}/api/mcp/servers/${encodeURIComponent(id)}`, { method: 'DELETE' });
      fetchServers();
    } catch (e: any) {
      setError(e.message);
    }
  };

  return (
    <div className="w-80 bg-surface border-r border-border flex flex-col h-full text-xs p-4 overflow-y-auto space-y-5">
      {/* MCP Servers Section */}
      <div className="space-y-3">
        <div className="border-b border-border pb-2 flex items-center justify-between">
          <div className="font-bold text-textPrimary flex items-center space-x-2">
            <Server className="w-4 h-4 text-accent" />
            <span>MCP Servers ({servers.length})</span>
          </div>
          <div className="flex items-center space-x-1">
            <button onClick={fetchServers} className="p-1 text-textSecondary hover:text-white" title="Refresh MCP servers">
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            </button>
            <button onClick={() => setShowAdd((v) => !v)} className="p-1 text-primary hover:text-white" title="Add MCP server">
              <Plus className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        {error && <p className="text-[10px] text-red-400">{error}</p>}

        {showAdd && (
          <div className="p-2.5 bg-background border border-primary/40 rounded-lg space-y-2">
            <input
              type="text"
              value={serverId}
              onChange={(e) => setServerId(e.target.value)}
              placeholder="server-id (e.g. my-github)"
              className="w-full bg-surface border border-border rounded p-1.5 text-[11px] text-textPrimary outline-none"
            />
            <select
              value={transport}
              onChange={(e) => setTransport(e.target.value as 'http' | 'stdio')}
              className="w-full bg-surface border border-border rounded p-1.5 text-[11px] text-textPrimary outline-none"
            >
              <option value="http">HTTP / JSON-RPC URL</option>
              <option value="stdio">Local stdio command</option>
            </select>
            <input
              type="text"
              value={endpoint}
              onChange={(e) => setEndpoint(e.target.value)}
              placeholder={transport === 'http' ? 'http://localhost:9000/mcp' : 'npx'}
              className="w-full bg-surface border border-border rounded p-1.5 text-[11px] font-mono text-textPrimary outline-none"
            />
            <button
              onClick={handleAddServer}
              className="w-full bg-primary hover:bg-primary/80 text-white font-bold py-1.5 rounded text-[11px]"
            >
              Save MCP Server
            </button>
          </div>
        )}

        <div className="space-y-2">
          {servers.map((srv) => (
            <div key={srv.server_id} className="p-2.5 bg-background border border-border rounded-lg space-y-1">
              <div className="flex items-center justify-between">
                <span className="font-bold text-textPrimary text-[11px]">{srv.name || srv.server_id}</span>
                <div className="flex items-center space-x-1.5">
                  <span
                    className={`px-1.5 py-0.5 rounded text-[9px] font-bold uppercase ${
                      srv.status === 'active'
                        ? 'bg-emerald-500/20 text-emerald-400'
                        : srv.status === 'configured'
                        ? 'bg-blue-500/20 text-blue-400'
                        : srv.status === 'error'
                        ? 'bg-red-500/20 text-red-400'
                        : 'bg-slate-700/60 text-slate-300'
                    }`}
                  >
                    {srv.status}
                  </span>
                  <button onClick={() => handleDelete(srv.server_id)} className="text-textSecondary hover:text-red-400">
                    <Trash2 className="w-3 h-3" />
                  </button>
                </div>
              </div>
              {srv.description && <p className="text-[10px] text-textSecondary leading-snug">{srv.description}</p>}
              <div className="text-[10px] font-mono text-accent truncate">
                {srv.transport}: {srv.url || srv.command || 'not set'}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Extensions Section */}
      <div className="space-y-3">
        <div className="border-b border-border pb-2 font-bold text-textPrimary flex items-center space-x-2">
          <Blocks className="w-4 h-4 text-primary" />
          <span>IDE Extensions</span>
        </div>

        <div className="space-y-2.5">
          {extensions.map((ext) => (
            <div key={ext.id} className="p-3 bg-background border border-border rounded-lg space-y-2">
              <div className="flex items-center justify-between">
                <span className="font-bold text-textPrimary">{ext.name}</span>
                <span className="text-[10px] text-textSecondary bg-surface px-1.5 py-0.5 rounded">
                  v{ext.version}
                </span>
              </div>
              <p className="text-textSecondary text-[11px] leading-tight">{ext.description}</p>
              <div className="flex items-center justify-between pt-1">
                <span className="text-[10px] text-textSecondary italic">By {ext.author}</span>
                <button
                  onClick={() => toggleExtension(ext.id)}
                  className={`px-2.5 py-1 rounded text-[11px] font-bold flex items-center space-x-1 transition ${
                    ext.installed
                      ? 'bg-success/20 text-success border border-success/40'
                      : 'bg-primary hover:bg-primary/80 text-white'
                  }`}
                >
                  {ext.installed ? (
                    <>
                      <CheckCircle2 className="w-3 h-3" />
                      <span>Enabled</span>
                    </>
                  ) : (
                    <>
                      <Download className="w-3 h-3" />
                      <span>Install</span>
                    </>
                  )}
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
