import React, { useState } from 'react';
import { Search, Replace, RefreshCw, FileText } from 'lucide-react';
import { useIDEStore } from '../../store/ideStore';

export const GlobalSearchPanel: React.FC = () => {
  const { openFile } = useIDEStore();
  const [searchQuery, setSearchQuery] = useState('');
  const [replaceQuery, setReplaceQuery] = useState('');
  const [results, setResults] = useState<{ file: string; line: number; content: string }[]>([]);
  const [loading, setLoading] = useState(false);
  const [replaceCount, setReplaceCount] = useState<number | null>(null);

  const handleSearch = async () => {
    if (!searchQuery.trim()) return;
    setLoading(true);
    setReplaceCount(null);
    try {
      const res = await fetch(`http://localhost:8000/api/workspace/search?query=${encodeURIComponent(searchQuery)}`);
      if (res.ok) {
        const data = await res.json();
        setResults(data.matches || []);
      }
    } catch (e) {
      console.error('Search error:', e);
    } finally {
      setLoading(false);
    }
  };

  const handleReplaceAll = async () => {
    if (!searchQuery.trim() || !replaceQuery.trim()) return;
    setLoading(true);
    try {
      const res = await fetch('http://localhost:8000/api/workspace/search/replace', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ search_query: searchQuery, replace_query: replaceQuery }),
      });
      if (res.ok) {
        const data = await res.json();
        setReplaceCount(data.modified_count || 0);
        handleSearch();
      }
    } catch (e) {
      console.error('Replace error:', e);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="w-80 bg-surface border-r border-border flex flex-col h-full text-xs p-4 overflow-y-auto space-y-4">
      <div className="border-b border-border pb-3 font-bold text-textPrimary flex items-center space-x-2">
        <Search className="w-4 h-4 text-primary" />
        <span>Global Search & Replace</span>
      </div>

      <div className="space-y-2">
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
          placeholder="Search in files..."
          className="w-full bg-background border border-border text-textPrimary p-2 rounded outline-none focus:border-primary text-xs"
        />

        <input
          type="text"
          value={replaceQuery}
          onChange={(e) => setReplaceQuery(e.target.value)}
          placeholder="Replace with..."
          className="w-full bg-background border border-border text-textPrimary p-2 rounded outline-none focus:border-primary text-xs"
        />

        <div className="flex items-center space-x-2 pt-1">
          <button
            onClick={handleSearch}
            disabled={loading}
            className="flex-1 bg-primary hover:bg-primary/80 text-white font-bold p-1.5 rounded transition flex items-center justify-center space-x-1"
          >
            <Search className="w-3.5 h-3.5" />
            <span>Search</span>
          </button>
          <button
            onClick={handleReplaceAll}
            disabled={loading}
            className="flex-1 bg-accent hover:bg-accent/80 text-white font-bold p-1.5 rounded transition flex items-center justify-center space-x-1"
          >
            <Replace className="w-3.5 h-3.5" />
            <span>Replace All</span>
          </button>
        </div>
      </div>

      {replaceCount !== null && (
        <div className="p-2 bg-success/20 text-success rounded text-center font-bold">
          Replaced occurrences across {replaceCount} file(s)!
        </div>
      )}

      {/* Results List */}
      <div className="flex-1 overflow-y-auto space-y-2">
        <span className="font-bold text-textSecondary uppercase tracking-wider text-[10px]">
          Results ({results.length})
        </span>
        {results.map((item, idx) => (
          <div
            key={idx}
            onClick={async () => {
              const res = await fetch(`http://localhost:8000/api/workspace/file?path=${encodeURIComponent(item.file)}`);
              if (res.ok) {
                const d = await res.json();
                openFile(item.file, d.content || '');
              }
            }}
            className="p-2 bg-background hover:bg-panel border border-border rounded cursor-pointer transition space-y-1"
          >
            <div className="flex items-center space-x-1.5 font-semibold text-primary truncate">
              <FileText className="w-3.5 h-3.5" />
              <span>{item.file}</span>
            </div>
            <p className="font-mono text-[11px] text-textSecondary truncate">{item.content}</p>
          </div>
        ))}
      </div>
    </div>
  );
};
