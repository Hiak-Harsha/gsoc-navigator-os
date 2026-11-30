import React, { useEffect, useState, useCallback } from 'react';
import { api } from '../api/client';
import { BentoCard } from '../components/magic/BentoCard';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Activity, Bot, Database, RefreshCw, ShieldCheck, Users } from 'lucide-react';

interface AdminViewProps {
  showToast: (msg: string, error?: boolean) => void;
}

export const AdminView: React.FC<AdminViewProps> = ({ showToast }) => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [aiTestResult, setAiTestResult] = useState<any>(null);
  const [testingAi, setTestingAi] = useState(false);
  const [syncingUserId, setSyncingUserId] = useState<number | null>(null);
  const [backingUp, setBackingUp] = useState(false);
  const [restoringFile, setRestoringFile] = useState<string | null>(null);
  const [selectedUser, setSelectedUser] = useState<any>(null);

  const loadOverview = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.getAdminOverview();
      setData(res);
    } catch (err: any) {
      showToast(err?.message || 'Failed to load admin overview', true);
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadOverview();
  }, [loadOverview]);

  const handleTestAi = async () => {
    setTestingAi(true);
    try {
      const res = await api.adminTestAi();
      setAiTestResult(res);
      showToast(`AI diagnostic passed (${res.source} in ${res.latency_ms}ms)`);
    } catch (err: any) {
      showToast(err?.message || 'AI diagnostic failed', true);
    } finally {
      setTestingAi(false);
    }
  };

  const handleSyncUser = async (userId: number) => {
    setSyncingUserId(userId);
    try {
      const res = await api.adminSyncUser(userId);
      showToast(`Synced ${res.synced || 0} PR(s) for ${res.username || `user #${userId}`}`);
      await loadOverview();
    } catch (err: any) {
      showToast(err?.message || 'Failed to sync user PRs', true);
    } finally {
      setSyncingUserId(null);
    }
  };

  const handleBackupDb = async () => {
    setBackingUp(true);
    try {
      const res = await api.adminBackupDb();
      showToast(res.status === 'ok' ? 'Database backup created' : res.message || 'Backup skipped');
      await loadOverview();
    } catch (err: any) {
      showToast(err?.message || 'Backup failed', true);
    } finally {
      setBackingUp(false);
    }
  };

  const handleRollbackDb = async (filename: string) => {
    setRestoringFile(filename);
    try {
      await api.adminRollbackDb(filename);
      showToast(`Database rolled back to ${filename}`);
      await loadOverview();
    } catch (err: any) {
      showToast(err?.message || 'Rollback failed', true);
    } finally {
      setRestoringFile(null);
    }
  };

  const handleInspectUser = async (userId: number) => {
    try {
      const res = await api.adminGetUserDetails(userId);
      setSelectedUser(res);
    } catch (err: any) {
      showToast(err?.message || 'Failed to load user details', true);
    }
  };

  const handleRecalculateUser = async (userId: number) => {
    try {
      const res = await api.adminRecalculateUser(userId);
      showToast(`Recalculated: ${res.analytics.readiness_score}% (Stage ${res.analytics.stage})`);
      await loadOverview();
      if (selectedUser?.user?.id === userId) {
        await handleInspectUser(userId);
      }
    } catch (err: any) {
      showToast(err?.message || 'Recalculation failed', true);
    }
  };

  if (loading && !data) {
    return <div className="p-6 text-sm text-[var(--ink-muted)]">Loading admin diagnostics...</div>;
  }

  if (!data) {
    return <div className="p-6 text-sm text-red-500">Admin diagnostics unavailable.</div>;
  }

  const aiHealth = data.system?.ai_health || {};

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-[var(--accent-bright)]" />
            <h2 className="text-lg font-semibold tracking-tight">Admin Diagnostics &amp; Site Health</h2>
            <Badge tone="accent">Admin Only</Badge>
          </div>
          <p className="mt-1 text-xs text-[var(--ink-muted)]">
            Monitor active users, AI provider health, database backend, and worker events.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" onClick={handleTestAi} disabled={testingAi}>
            <Bot className="mr-1.5 h-3.5 w-3.5" />
            {testingAi ? 'Testing AI...' : 'Run AI Ping'}
          </Button>
          <Button onClick={loadOverview}>
            <RefreshCw className="mr-1.5 h-3.5 w-3.5" />
            Refresh
          </Button>
        </div>
      </div>

      {/* System Summary Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <BentoCard className="p-4">
          <div className="flex items-center justify-between text-xs text-[var(--ink-muted)]">
            <span>Registered Users</span>
            <Users className="h-4 w-4" />
          </div>
          <div className="mt-2 text-2xl font-semibold">{data.totals?.users ?? 0}</div>
          <div className="mt-1 text-[11px] text-[var(--ink-muted)]">
            {data.totals?.contributions ?? 0} PRs · {data.totals?.proposals ?? 0} Proposals
          </div>
        </BentoCard>

        <BentoCard className="p-4">
          <div className="flex items-center justify-between text-xs text-[var(--ink-muted)]">
            <span>Database Engine</span>
            <Database className="h-4 w-4" />
          </div>
          <div className="mt-2 text-lg font-semibold">{data.system?.database_backend}</div>
          <div className="mt-1 text-[11px] text-[var(--ink-muted)]">Env: {data.system?.environment}</div>
        </BentoCard>

        <BentoCard className="p-4">
          <div className="flex items-center justify-between text-xs text-[var(--ink-muted)]">
            <span>AI Agent Provider</span>
            <Bot className="h-4 w-4" />
          </div>
          <div className="mt-2 truncate text-lg font-semibold">{aiHealth.provider || 'unknown'}</div>
          <div className="mt-1 truncate text-[11px] text-[var(--ink-muted)]">{aiHealth.message}</div>
        </BentoCard>

        <BentoCard className="p-4">
          <div className="flex items-center justify-between text-xs text-[var(--ink-muted)]">
            <span>Worker &amp; GitHub</span>
            <Activity className="h-4 w-4" />
          </div>
          <div className="mt-2 text-lg font-semibold">
            {data.system?.github_server_token_configured ? 'Server Token OK' : 'Per-User / Public'}
          </div>
          <div className="mt-1 text-[11px] text-[var(--ink-muted)]">
            Poll interval: {data.system?.monitoring_interval_seconds}s
          </div>
        </BentoCard>
      </div>

      {aiTestResult && (
        <BentoCard className="p-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold">Live AI Ping Result ({aiTestResult.source})</span>
            <Badge tone="emerald">{aiTestResult.latency_ms} ms</Badge>
          </div>
          <p className="mt-2 text-xs text-[var(--ink-secondary)]">{aiTestResult.sample_output}</p>
        </BentoCard>
      )}

      {/* User Directory */}
      <BentoCard className="p-4">
        <h3 className="mb-3 text-sm font-semibold">User Workspaces</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b text-[var(--ink-muted)]">
                <th className="py-2 pr-3">User</th>
                <th className="py-2 pr-3">GitHub</th>
                <th className="py-2 pr-3">University</th>
                <th className="py-2 pr-3">PRs / Proposals</th>
                <th className="py-2 pr-3">Last Login</th>
                <th className="py-2 text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {(data.users || []).map((u: any) => (
                <tr key={u.id} className="border-b last:border-0">
                  <td className="py-2.5 pr-3">
                    <div className="font-medium">
                      {u.name}{' '}
                      {u.is_admin && (
                        <Badge tone="accent" className="ml-1">
                          Admin
                        </Badge>
                      )}
                    </div>
                    <div className="text-[11px] text-[var(--ink-muted)]">{u.email}</div>
                  </td>
                  <td className="py-2.5 pr-3 font-mono">
                    {u.github_username ? `@${u.github_username}` : <span className="text-[var(--ink-muted)]">—</span>}
                  </td>
                  <td className="py-2.5 pr-3">{u.university || '—'}</td>
                  <td className="py-2.5 pr-3">
                    {u.pr_count} PRs · {u.proposal_count} Proposals
                  </td>
                  <td className="py-2.5 pr-3 text-[var(--ink-muted)]">
                    {u.last_login_at ? new Date(u.last_login_at).toLocaleString() : '—'}
                  </td>
                  <td className="py-2.5 align-middle">
                    <div className="flex items-center justify-end gap-1.5 whitespace-nowrap">
                      <Button size="sm" variant="outline" onClick={() => handleInspectUser(u.id)}>
                        Details
                      </Button>
                      <Button size="sm" variant="outline" onClick={() => handleRecalculateUser(u.id)}>
                        Recalc ({u.overall_readiness_score}%)
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        disabled={!u.github_username || syncingUserId === u.id}
                        onClick={() => handleSyncUser(u.id)}
                      >
                        {syncingUserId === u.id ? 'Syncing...' : 'Sync PRs'}
                      </Button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </BentoCard>

      {selectedUser && (
        <BentoCard className="p-4">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold">
                User Details: {selectedUser.user.name} ({selectedUser.user.email})
              </h3>
              <p className="text-[11px] text-[var(--ink-muted)]">
                Stage {selectedUser.analytics.stage} · Readiness {selectedUser.analytics.readiness_score}% · Goal:{' '}
                {selectedUser.user.gsoc_goal} · {selectedUser.user.weekly_hours} hrs/wk
              </p>
            </div>
            <Button variant="outline" onClick={() => setSelectedUser(null)}>
              Close
            </Button>
          </div>
          <div className="grid gap-3 text-xs sm:grid-cols-3">
            <div className="rounded-lg border bg-[var(--canvas)] p-3">
              <div className="mb-1 font-semibold">PRs ({selectedUser.contributions.length})</div>
              {selectedUser.contributions.length === 0 ? (
                <p className="text-[var(--ink-muted)]">No PRs yet</p>
              ) : (
                selectedUser.contributions.slice(0, 5).map((c: any) => (
                  <div key={c.id} className="truncate py-0.5">
                    [{c.status}] {c.title}
                  </div>
                ))
              )}
            </div>
            <div className="rounded-lg border bg-[var(--canvas)] p-3">
              <div className="mb-1 font-semibold">Proposals ({selectedUser.proposals.length})</div>
              {selectedUser.proposals.length === 0 ? (
                <p className="text-[var(--ink-muted)]">No proposals yet</p>
              ) : (
                selectedUser.proposals.map((p: any) => (
                  <div key={p.id} className="truncate py-0.5">
                    [{p.status}] {p.title}
                  </div>
                ))
              )}
            </div>
            <div className="rounded-lg border bg-[var(--canvas)] p-3">
              <div className="mb-1 font-semibold">Skills ({selectedUser.skills.length})</div>
              {selectedUser.skills.map((s: any, i: number) => (
                <div key={i} className="truncate py-0.5">
                  {s.name} (Lvl {s.level})
                </div>
              ))}
            </div>
          </div>
        </BentoCard>
      )}

      {/* Database Backups & Rollback */}
      <BentoCard className="p-4">
        <div className="mb-3 flex items-center justify-between">
          <div>
            <h3 className="text-sm font-semibold">Database Backups &amp; Rollback</h3>
            <p className="text-[11px] text-[var(--ink-muted)]">
              Automatic pre-migration snapshots + manual restore points.
            </p>
          </div>
          <Button variant="outline" onClick={handleBackupDb} disabled={backingUp}>
            {backingUp ? 'Creating Backup...' : 'Create Backup Now'}
          </Button>
        </div>
        {(!data.backups || data.backups.length === 0) ? (
          <p className="text-xs text-[var(--ink-muted)]">No local SQLite backups yet.</p>
        ) : (
          <div className="space-y-2">
            {data.backups.map((b: any) => (
              <div key={b.filename} className="flex items-center justify-between rounded-lg border bg-[var(--canvas)] px-3 py-2 text-xs">
                <div>
                  <span className="font-mono font-medium">{b.filename}</span>
                  <span className="ml-2 text-[11px] text-[var(--ink-muted)]">
                    {b.size_kb} KB · {new Date(b.created_at).toLocaleString()}
                  </span>
                </div>
                <Button
                  size="sm"
                  variant="outline"
                  disabled={restoringFile === b.filename}
                  onClick={() => handleRollbackDb(b.filename)}
                >
                  {restoringFile === b.filename ? 'Restoring...' : 'Restore'}
                </Button>
              </div>
            ))}
          </div>
        )}
      </BentoCard>

      {/* Recent Events / Errors */}
      <BentoCard className="p-4">
        <h3 className="mb-2 text-sm font-semibold">Recent System &amp; Worker Events</h3>
        {(!data.recent_events || data.recent_events.length === 0) ? (
          <p className="text-xs text-[var(--ink-muted)]">No errors or warnings recorded since server start.</p>
        ) : (
          <div className="space-y-2">
            {data.recent_events.map((ev: any, idx: number) => (
              <div key={idx} className="rounded-lg border bg-[var(--canvas)] px-3 py-2 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-mono font-semibold">
                    [{ev.level}] {ev.source}
                  </span>
                  <span className="text-[11px] text-[var(--ink-muted)]">{ev.timestamp}</span>
                </div>
                <div className="mt-1 text-[var(--ink-secondary)]">{ev.message}</div>
              </div>
            ))}
          </div>
        )}
      </BentoCard>
    </div>
  );
};
