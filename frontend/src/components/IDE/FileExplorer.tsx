import React, { useEffect, useState } from 'react';
import {
  Folder, File, ChevronRight, ChevronDown, FolderOpen, RefreshCw,
  AlertCircle, Check, Sparkles, ArrowLeft, HardDrive, Home, X,
} from 'lucide-react';
import { useIDEStore, FileNode, API_BASE } from '../../store/ideStore';

interface RecentProject {
  name: string;
  path: string;
  parent: string;
}

interface DirEntry {
  name: string;
  path: string;
  is_directory: boolean;
}

export const FileExplorer: React.FC = () => {
  const { fileTree, setFileTree, openFile, activeWorkspacePath, resetWorkspace } = useIDEStore();
  const [expanded, setExpanded] = useState<Record<string, boolean>>({});
  const [loading, setLoading] = useState(false);
  const [openModal, setOpenModal] = useState(false);
  const [folderInputPath, setFolderInputPath] = useState('');
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [recentProjects, setRecentProjects] = useState<RecentProject[]>([]);

  // Directory Browser State
  const [currentBrowserPath, setCurrentBrowserPath] = useState<string>('');
  const [parentBrowserPath, setParentBrowserPath] = useState<string | null>(null);
  const [homeBrowserPath, setHomeBrowserPath] = useState<string>('');
  const [browserDirs, setBrowserDirs] = useState<DirEntry[]>([]);
  const [browserLoading, setBrowserLoading] = useState<boolean>(false);

  const fetchTree = async () => {
    if (!activeWorkspacePath) return;
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/workspace/tree?path=${encodeURIComponent(activeWorkspacePath)}`);
      if (res.ok) {
        const data = await res.json();
        setFileTree(data.tree || []);
      }
    } catch (e) {
      console.error('Failed to fetch file tree:', e);
    } finally {
      setLoading(false);
    }
  };

  const fetchRecentProjects = async () => {
    try {
      const res = await fetch(`${API_BASE}/api/workspace/recent`);
      if (res.ok) {
        const data = await res.json();
        setRecentProjects(data.projects || []);
      }
    } catch (e) {
      console.error('Failed to fetch recent projects:', e);
    }
  };

  const fetchBrowserDirs = async (targetPath?: string) => {
    setBrowserLoading(true);
    setErrorMessage(null);
    try {
      const url = targetPath
        ? `${API_BASE}/api/workspace/dirs?path=${encodeURIComponent(targetPath)}`
        : `${API_BASE}/api/workspace/dirs`;
      const res = await fetch(url);
      if (res.ok) {
        const data = await res.json();
        setCurrentBrowserPath(data.current_path || '');
        setParentBrowserPath(data.parent_path || null);
        if (data.home_path) setHomeBrowserPath(data.home_path);
        setBrowserDirs(data.directories || []);
        setFolderInputPath(data.current_path || '');
      }
    } catch (e) {
      console.error('Failed to fetch directory list:', e);
    } finally {
      setBrowserLoading(false);
    }
  };

  useEffect(() => {
    fetchTree();
    const onChanged = () => fetchTree();
    window.addEventListener('deepcode:workspace-changed', onChanged);
    return () => window.removeEventListener('deepcode:workspace-changed', onChanged);
  }, [activeWorkspacePath]);

  useEffect(() => {
    if (openModal) {
      setErrorMessage(null);
      fetchRecentProjects();
      // Start directly in the host home directory (Desktop, Downloads, Documents, etc.)
      fetchBrowserDirs();
    }
  }, [openModal]);

  const toggleExpand = (path: string) => {
    setExpanded((prev) => ({ ...prev, [path]: !prev[path] }));
  };

  const handleOpenFolderSubmit = async (targetPath?: string) => {
    const pathToOpen = (targetPath !== undefined ? targetPath : folderInputPath).trim();
    if (!pathToOpen) return;
    setLoading(true);
    setErrorMessage(null);
    try {
      const res = await fetch(`${API_BASE}/api/workspace/open`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path: pathToOpen }),
      });

      if (res.ok) {
        const data = await res.json();
        setExpanded({});
        resetWorkspace(data.workspace_path, data.tree);
        setFolderInputPath(data.workspace_path);
        setOpenModal(false);
      } else {
        const errData = await res.json().catch(() => ({}));
        setErrorMessage(errData.detail || `Could not find folder '${pathToOpen}'`);
      }
    } catch (e: any) {
      setErrorMessage(`Network error: ${e.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleFileClick = async (node: FileNode) => {
    if (node.is_directory) {
      toggleExpand(node.path);
    } else {
      try {
        const targetPath = node.full_path || node.path;
        const res = await fetch(`${API_BASE}/api/workspace/file?path=${encodeURIComponent(targetPath)}`);
        if (res.ok) {
          const data = await res.json();
          openFile(node.path, data.content || '');
        }
      } catch (e) {
        console.error('Failed to read file:', e);
      }
    }
  };

  const renderNode = (node: FileNode, level: number = 0) => {
    const isExpanded = expanded[node.path];

    return (
      <div key={node.path} className="select-none">
        <div
          onClick={() => handleFileClick(node)}
          style={{ paddingLeft: `${level * 12 + 8}px` }}
          className="flex items-center space-x-1.5 py-1 px-2 hover:bg-surface rounded text-xs cursor-pointer text-textPrimary hover:text-white transition"
        >
          {node.is_directory ? (
            <>
              {isExpanded ? <ChevronDown className="w-3.5 h-3.5 text-textSecondary shrink-0" /> : <ChevronRight className="w-3.5 h-3.5 text-textSecondary shrink-0" />}
              <Folder className="w-3.5 h-3.5 text-warning fill-warning/20 shrink-0" />
            </>
          ) : (
            <>
              <span className="w-3.5 h-3.5 shrink-0" />
              <File className="w-3.5 h-3.5 text-primary shrink-0" />
            </>
          )}
          <span className="truncate">{node.name}</span>
        </div>

        {node.is_directory && isExpanded && node.children && (
          <div>{node.children.map((child) => renderNode(child, level + 1))}</div>
        )}
      </div>
    );
  };

  return (
    <div className="w-64 shrink-0 bg-surface border-r border-border flex flex-col h-full text-xs">
      {/* File Explorer Header */}
      <div className="p-3 border-b border-border space-y-2">
        <div className="flex items-center justify-between font-semibold text-textSecondary uppercase tracking-wider">
          <span>Explorer</span>
          <button onClick={fetchTree} className="p-1 hover:text-white rounded" title="Refresh Tree">
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>

        <button
          onClick={() => setOpenModal(true)}
          className="w-full bg-primary/10 hover:bg-primary/20 text-primary border border-primary/30 py-1.5 px-2 rounded font-bold flex items-center justify-center space-x-1.5 transition text-xs"
        >
          <FolderOpen className="w-3.5 h-3.5 text-warning" />
          <span>Open Project Folder</span>
        </button>
      </div>

      {/* Directory File Tree */}
      <div className="flex-1 overflow-y-auto py-2">
        {fileTree.length === 0 ? (
          <div className="p-4 text-textSecondary text-center italic space-y-2">
            <p>No project loaded</p>
            <button onClick={() => setOpenModal(true)} className="text-primary underline hover:text-primary/80">
              Select local folder
            </button>
          </div>
        ) : (
          fileTree.map((node) => renderNode(node))
        )}
      </div>

      {/* Clean Project Folder Picker Modal */}
      {openModal && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-surface border border-border rounded-xl p-5 max-w-xl w-full shadow-2xl space-y-4 text-xs">
            <div className="flex items-center justify-between border-b border-border pb-3">
              <div className="flex items-center space-x-2 font-bold text-sm">
                <FolderOpen className="w-5 h-5 text-warning" />
                <h3 className="text-white">Open Local Project</h3>
              </div>
              <button onClick={() => setOpenModal(false)} className="text-textSecondary hover:text-white p-1">
                <X className="w-4 h-4" />
              </button>
            </div>

            {errorMessage && (
              <div className="bg-danger/10 border border-danger/40 p-2.5 rounded text-danger flex items-start space-x-2">
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                <span className="font-semibold leading-snug">{errorMessage}</span>
              </div>
            )}

            {/* Folder Path Input */}
            <div className="space-y-1.5">
              <label className="font-bold text-textPrimary text-[11px]">Project Path or Folder Name</label>
              <input
                type="text"
                value={folderInputPath}
                onChange={(e) => {
                  setFolderInputPath(e.target.value);
                  setErrorMessage(null);
                }}
                onKeyDown={(e) => e.key === 'Enter' && handleOpenFolderSubmit(folderInputPath)}
                placeholder="Paste path (e.g. C:\Users\...\Downloads\mentorx-ai) or folder name"
                className="w-full bg-background border border-border text-white p-2 rounded font-mono outline-none focus:border-primary text-xs"
              />
            </div>

            {/* Interactive Directory Browser */}
            <div className="space-y-2 border border-border rounded-lg p-3 bg-background">
              <div className="flex items-center justify-between border-b border-border pb-2 gap-2">
                <div className="flex items-center space-x-1.5 font-mono text-[11px] text-white truncate" title={currentBrowserPath}>
                  <HardDrive className="w-3.5 h-3.5 text-primary shrink-0" />
                  <span className="truncate">{currentBrowserPath || '/'}</span>
                </div>

                <div className="flex items-center space-x-1.5 shrink-0">
                  {homeBrowserPath && (
                    <button
                      onClick={() => fetchBrowserDirs(homeBrowserPath)}
                      className="px-2 py-1 bg-panel hover:bg-border rounded text-textPrimary hover:text-white flex items-center space-x-1 text-[10px] font-semibold"
                      title="Go to Home Folder"
                    >
                      <Home className="w-3 h-3 text-accent" />
                      <span>Home</span>
                    </button>
                  )}
                  {parentBrowserPath && (
                    <button
                      onClick={() => fetchBrowserDirs(parentBrowserPath)}
                      className="px-2 py-1 bg-panel hover:bg-border rounded text-textPrimary hover:text-white flex items-center space-x-1 text-[10px] font-semibold"
                      title="Up One Folder"
                    >
                      <ArrowLeft className="w-3 h-3 text-warning" />
                      <span>Up</span>
                    </button>
                  )}
                </div>
              </div>

              <div className="max-h-52 overflow-y-auto space-y-0.5">
                {browserLoading ? (
                  <div className="p-4 text-textSecondary text-center italic">Loading folders...</div>
                ) : browserDirs.length === 0 ? (
                  <div className="p-4 text-textSecondary text-center italic">No subfolders here — click &ldquo;Open Selected Folder&rdquo; to load this project.</div>
                ) : (
                  browserDirs.map((dir) => (
                    <div
                      key={dir.path}
                      onClick={() => fetchBrowserDirs(dir.path)}
                      className="p-1.5 hover:bg-surface rounded cursor-pointer flex items-center justify-between text-textPrimary hover:text-white transition group"
                    >
                      <div className="flex items-center space-x-2 truncate">
                        <Folder className="w-3.5 h-3.5 text-warning group-hover:fill-warning/30 shrink-0" />
                        <span className="font-semibold truncate">{dir.name}</span>
                      </div>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleOpenFolderSubmit(dir.path);
                        }}
                        className="opacity-0 group-hover:opacity-100 bg-primary/20 hover:bg-primary text-primary hover:text-white px-2 py-0.5 rounded text-[10px] font-bold transition"
                      >
                        Open
                      </button>
                    </div>
                  ))
                )}
              </div>
            </div>

            {/* Detected Local Projects */}
            {recentProjects.length > 0 && (
              <div className="space-y-1.5">
                <label className="font-bold text-textSecondary uppercase text-[10px] flex items-center space-x-1">
                  <Sparkles className="w-3 h-3 text-accent" />
                  <span>Detected Local Projects</span>
                </label>
                <div className="flex items-center gap-1.5 overflow-x-auto pb-1">
                  {recentProjects.slice(0, 10).map((proj) => (
                    <button
                      key={proj.path}
                      onClick={() => handleOpenFolderSubmit(proj.path)}
                      title={`${proj.parent}/${proj.name}`}
                      className="bg-panel hover:bg-primary/20 text-textPrimary hover:text-primary px-2.5 py-1 rounded border border-border text-[11px] font-semibold whitespace-nowrap transition flex items-center space-x-1"
                    >
                      <Folder className="w-3 h-3 text-warning shrink-0" />
                      <span>{proj.name}</span>
                    </button>
                  ))}
                </div>
              </div>
            )}

            <div className="flex items-center justify-end space-x-2 pt-2 border-t border-border">
              <button
                onClick={() => setOpenModal(false)}
                className="px-3 py-1.5 rounded bg-panel hover:bg-border text-textSecondary font-semibold"
              >
                Cancel
              </button>
              <button
                onClick={() => handleOpenFolderSubmit(folderInputPath)}
                disabled={loading || !folderInputPath.trim()}
                className="flex items-center space-x-1 px-4 py-1.5 rounded bg-primary hover:bg-primary/80 disabled:opacity-50 text-white font-bold"
              >
                <Check className="w-3.5 h-3.5" />
                <span>{loading ? 'Opening...' : 'Open Selected Folder'}</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
