import React, { useState, useEffect, useMemo } from 'react';
import { api } from '../api/client';
import {
  ArrowRight,
  Bell,
  Check,
  CheckCheck,
  ExternalLink,
  GitPullRequest,
  MessageSquare,
  RefreshCw,
} from 'lucide-react';
import { Badge, type BadgeTone } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { cn } from '../lib/utils';

export interface NotificationsViewProps {
  showToast?: (msg: string, error?: boolean) => void;
  onNavigate?: (view: any) => void;
  onNotificationsRead?: () => void;
}

type FilterTab = 'all' | 'maintainer' | 'ci' | 'sources';

export const NotificationsView: React.FC<NotificationsViewProps> = ({
  showToast,
  onNavigate,
  onNotificationsRead,
}) => {
  const [notifications, setNotifications] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [activeTab, setActiveTab] = useState<FilterTab>('all');

  useEffect(() => {
    loadNotifications();
  }, []);

  const loadNotifications = async () => {
    try {
      setLoading(true);
      const data = await api.getNotifications();
      setNotifications(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleSyncNow = async () => {
    try {
      setSyncing(true);
      await api.syncPRLiveStatus();
      const data = await api.getNotifications();
      setNotifications(data);
      showToast?.('Synced live GitHub PRs, comments, and CI alerts');
    } catch (err) {
      console.error(err);
      showToast?.('Could not sync live GitHub PR alerts', true);
    } finally {
      setSyncing(false);
    }
  };

  const handleMarkRead = async (id: number) => {
    try {
      await api.markNotificationRead(id);
      setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
      showToast?.('Notification marked as read');
    } catch (err) {
      console.error(err);
      showToast?.('Failed to update notification', true);
    }
  };

  const handleMarkAllRead = async () => {
    try {
      await api.markAllNotificationsRead();
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
      onNotificationsRead?.();
      showToast?.('All notifications marked as read');
    } catch (err) {
      console.error(err);
      showToast?.('Failed to mark all notifications as read', true);
    }
  };

  const resolveDestination = (category: string): { view: string; label: string } => {
    if (['maintainer_response', 'ci_failure', 'ci_green', 'pr_merged', 'policy_warning'].includes(category)) {
      return { view: 'contributions', label: 'Open PR Tracker' };
    }
    if (['program_rules', 'timeline'].includes(category)) {
      return { view: 'timeline', label: 'Open Timeline' };
    }
    return { view: 'organizations', label: 'Open Organizations' };
  };

  const formatCategory = (category: string): string => {
    const map: Record<string, string> = {
      maintainer_response: 'Maintainer Reply',
      ci_failure: 'CI Failure',
      ci_green: 'CI Green',
      pr_merged: 'PR Merged',
      policy_warning: 'Bot Policy',
      source_update: 'GSoC Source',
    };
    return map[category] || category.replace(/_/g, ' ');
  };

  const filtered = useMemo(() => {
    return notifications.filter((n) => {
      if (activeTab === 'maintainer') return n.category === 'maintainer_response';
      if (activeTab === 'ci') return ['ci_failure', 'ci_green', 'pr_merged', 'policy_warning'].includes(n.category);
      if (activeTab === 'sources') return !['maintainer_response', 'ci_failure', 'ci_green', 'pr_merged', 'policy_warning'].includes(n.category);
      return true;
    });
  }, [notifications, activeTab]);

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  if (loading) {
    return (
      <div className="rounded-xl border bg-[var(--surface)] py-20 text-center text-sm text-[var(--ink-muted)] shadow-apple">
        Loading persistent notification center...
      </div>
    );
  }

  return (
    <div className="space-y-5 animate-fade-up">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border bg-[var(--surface)] p-5 shadow-apple">
        <div className="flex items-start gap-3">
          <span className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[var(--amber-soft)] text-[var(--amber)]">
            <Bell className="h-5 w-5" />
          </span>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-lg font-bold tracking-tight text-[var(--ink)]">Persistent Notification Center</h1>
              {unreadCount > 0 && (
                <Badge tone="amber" className="font-mono text-[10.5px]">
                  {unreadCount} unread
                </Badge>
              )}
            </div>
            <p className="mt-0.5 text-[12.5px] text-[var(--ink-muted)]">
              Maintainer replies, PR reviews, CI status changes, merges, and deduplicated GSoC source updates.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button variant="secondary" size="sm" onClick={handleSyncNow} disabled={syncing}>
            <RefreshCw className={cn('h-3.5 w-3.5', syncing && 'animate-spin')} />
            <span>{syncing ? 'Syncing...' : 'Sync Live PRs'}</span>
          </Button>
          {unreadCount > 0 && (
            <Button variant="secondary" size="sm" onClick={handleMarkAllRead}>
              <CheckCheck className="h-3.5 w-3.5" />
              <span>Mark All Read</span>
            </Button>
          )}
        </div>
      </div>

      {/* Category Filter Tabs */}
      <div className="flex flex-wrap gap-2">
        {(
          [
            { id: 'all', label: `All (${notifications.length})` },
            {
              id: 'maintainer',
              label: `Maintainer Replies (${notifications.filter((n) => n.category === 'maintainer_response').length})`,
            },
            {
              id: 'ci',
              label: `CI & Merges (${notifications.filter((n) => ['ci_failure', 'ci_green', 'pr_merged', 'policy_warning'].includes(n.category)).length})`,
            },
            {
              id: 'sources',
              label: `GSoC Sources (${notifications.filter((n) => !['maintainer_response', 'ci_failure', 'ci_green', 'pr_merged', 'policy_warning'].includes(n.category)).length})`,
            },
          ] as { id: FilterTab; label: string }[]
        ).map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setActiveTab(tab.id)}
            className={cn(
              'rounded-lg border px-3 py-1.5 text-[12px] font-medium transition-colors cursor-pointer',
              activeTab === tab.id
                ? 'border-[var(--accent-bright)] bg-[var(--accent-soft)] text-[var(--accent-bright)]'
                : 'border-[var(--border)] bg-[var(--surface)] text-[var(--ink-muted)] hover:text-[var(--ink)]'
            )}
          >
            {tab.label}
          </button>
        ))}
      </div>

      <div className="space-y-3">
        {filtered.length === 0 ? (
          <div className="rounded-2xl border bg-[var(--surface)] py-16 text-center text-[13px] text-[var(--ink-muted)] shadow-apple">
            No notifications in this category yet. Click <strong>Sync Live PRs</strong> to check GitHub for updates.
          </div>
        ) : (
          filtered.map((notif) => {
            const pTone: BadgeTone =
              notif.priority === 'critical'
                ? 'rose'
                : notif.priority === 'high'
                  ? 'amber'
                  : 'accent';
            const dest = resolveDestination(notif.category);
            const isMaintainer = notif.category === 'maintainer_response';

            return (
              <article
                key={notif.id}
                className={cn(
                  'rounded-2xl border p-5 shadow-apple space-y-3 transition-all',
                  notif.is_read ? 'bg-[var(--input-bg)] opacity-75' : 'bg-[var(--surface)]',
                  isMaintainer && !notif.is_read && 'border-[var(--accent-bright)]/40'
                )}
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge tone={pTone} className="font-mono uppercase text-[10px]">
                      {notif.priority}
                    </Badge>
                    <Badge tone={isMaintainer ? 'emerald' : 'accent'} className="text-[10.5px]">
                      {isMaintainer ? (
                        <MessageSquare className="mr-1 h-3 w-3 inline" />
                      ) : (
                        <GitPullRequest className="mr-1 h-3 w-3 inline" />
                      )}
                      {formatCategory(notif.category)}
                    </Badge>
                    <h2 className="text-[14px] font-bold text-[var(--ink)]">{notif.title}</h2>
                  </div>

                  <div className="flex items-center gap-2">
                    {notif.created_at && (
                      <span className="font-mono text-[11px] text-[var(--ink-muted)]">
                        {new Date(notif.created_at).toLocaleString()}
                      </span>
                    )}
                    {!notif.is_read && (
                      <Button variant="secondary" size="sm" onClick={() => handleMarkRead(notif.id)}>
                        <Check className="h-3.5 w-3.5" />
                        <span>Mark Read</span>
                      </Button>
                    )}
                  </div>
                </div>

                <p className="text-[13px] leading-relaxed text-[var(--ink-secondary)] whitespace-pre-line">
                  {notif.summary}
                </p>

                {notif.personal_impact && (
                  <p className="text-[12px] text-[var(--ink-muted)]">
                    <strong className="text-[var(--ink-secondary)]">Impact:</strong> {notif.personal_impact}
                  </p>
                )}

                {notif.action_required && (
                  <div className="rounded-xl border border-[color:var(--emerald)]/30 bg-[var(--emerald-soft)] px-3 py-2 font-mono text-[11.5px] text-[var(--ink)]">
                    Action Required: {notif.action_required}
                  </div>
                )}

                <div className="flex flex-wrap items-center gap-2 pt-1">
                  {notif.source_url && (
                    <a
                      href={notif.source_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1.5 rounded-lg border bg-[var(--surface)] px-3 py-1.5 text-[12px] font-medium text-[var(--accent-bright)] hover:bg-[var(--accent-soft)] transition-colors"
                    >
                      <ExternalLink className="h-3.5 w-3.5" />
                      <span>Open on GitHub / Source</span>
                    </a>
                  )}
                  {onNavigate && (
                    <Button variant="secondary" size="sm" onClick={() => onNavigate(dest.view)}>
                      <span>{dest.label}</span>
                      <ArrowRight className="h-3.5 w-3.5" />
                    </Button>
                  )}
                </div>
              </article>
            );
          })
        )}
      </div>
    </div>
  );
};
