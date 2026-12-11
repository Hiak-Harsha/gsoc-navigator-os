import React, { useState, useEffect, useCallback, useRef } from 'react';
import { Sidebar } from './components/Sidebar';
import { Header } from './components/Header';
import { CommandPalette } from './components/CommandPalette';
import { CopilotSheet } from './components/CopilotSheet';
import { api, getAuthToken, setAuthToken } from './api/client';
import { probeBrowserOllama } from './api/ollamaBridge';
import { cn } from './lib/utils';

// Views
import { AuthView } from './views/AuthView';
import { AdminView } from './views/AdminView';
import { OnboardingView } from './views/OnboardingView';
import { OverviewView } from './views/OverviewView';
import { GSoCIntelligenceView } from './views/GSoCIntelligenceView';
import { OrganizationsView } from './views/OrganizationsView';
import { RepositoriesView } from './views/RepositoriesView';
import { ContributionsView } from './views/ContributionsView';
import { IssueExplorerView } from './views/IssueExplorerView';
import { ContributionMentorView } from './views/ContributionMentorView';
import { PullRequestsView } from './views/PullRequestsView';
import { SkillDevelopmentView } from './views/SkillDevelopmentView';
import { ProjectIdeasView } from './views/ProjectIdeasView';
import { ProposalStudioView } from './views/ProposalStudioView';
import { TimelineView } from './views/TimelineView';
import { NotificationsView } from './views/NotificationsView';
import { SettingsView } from './views/SettingsView';

export function App() {
  const [currentView, setCurrentView] = useState('overview');
  const [theme, setTheme] = useState<'light' | 'dark'>(() => {
    const saved = localStorage.getItem('gn_theme_v2');
    return saved === 'dark' ? 'dark' : 'light';
  });
  const [sidebarOpen, setSidebarOpen] = useState(() => localStorage.getItem('gn_sidebar_open') !== 'false');
  const [cmdOpen, setCmdOpen] = useState(false);
  const [copilotOpen, setCopilotOpen] = useState(false);

  const [readinessScore, setReadinessScore] = useState(15.0);
  const [userProfile, setUserProfile] = useState<any>(null);
  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(() => Boolean(getAuthToken()));
  const [authChecking, setAuthChecking] = useState<boolean>(() => Boolean(getAuthToken()));
  const autoSyncedRef = useRef(false);
  const [unreadNotifications, setUnreadNotifications] = useState(0);
  const [contributions, setContributions] = useState<any[]>([]);
  const [organizations, setOrganizations] = useState<any[]>([]);
  const [issues, setIssues] = useState<any[]>([]);
  const [activeCoachingIssueId, setActiveCoachingIssueId] = useState<number | undefined>(undefined);
  const [isSyncing, setIsSyncing] = useState(false);
  const [ollamaActive, setOllamaActive] = useState(false);
  const [desktopAlertsEnabled, setDesktopAlertsEnabled] = useState(() => {
    return typeof window !== 'undefined' && 'Notification' in window && Notification.permission === 'granted';
  });
  const seenNotificationIdsRef = useRef<Set<number>>(new Set());

  const [toast, setToast] = useState<{ msg: string; error: boolean; visible: boolean }>({
    msg: '',
    error: false,
    visible: false,
  });

  useEffect(() => {
    const html = document.documentElement;
    html.classList.remove('dark', 'light');
    html.classList.add(theme);
    localStorage.setItem('gn_theme_v2', theme);
  }, [theme]);

  useEffect(() => {
    localStorage.setItem('gn_sidebar_open', String(sidebarOpen));
  }, [sidebarOpen]);

  const showToast = useCallback((msg: string, error = false) => {
    setToast({ msg, error, visible: true });
    window.setTimeout(() => setToast((t) => ({ ...t, visible: false })), 3000);
  }, []);

  const fireDesktopAlertIfNew = useCallback((notifs: any[]) => {
    if (typeof window === 'undefined' || !('Notification' in window) || Notification.permission !== 'granted') {
      notifs.forEach((n) => seenNotificationIdsRef.current.add(n.id));
      return;
    }

    const initialLoad = seenNotificationIdsRef.current.size === 0;
    notifs.forEach((n) => {
      const isNew = !seenNotificationIdsRef.current.has(n.id);
      seenNotificationIdsRef.current.add(n.id);
      if (isNew && !initialLoad && (n.priority === 'critical' || n.priority === 'high')) {
        try {
          new Notification(n.title, {
            body: `${n.summary}${n.action_required ? ` — ${n.action_required}` : ''}`,
          });
        } catch {
          // Ignore browser restrictions on background focus
        }
      }
    });
  }, []);

  const refreshCoreState = useCallback(async () => {
    if (!getAuthToken()) return;
    try {
      const [profile, notifs, contribs, orgs, issueList, aiStatus, browserOllama] = await Promise.all([
        api.getProfile(),
        api.getNotifications(true),
        api.getContributions().catch(() => []),
        api.getOrganizations().catch(() => []),
        api.getIssues().catch(() => []),
        api.getAiStatus().catch(() => null),
        probeBrowserOllama(),
      ]);

      if (profile) {
        setUserProfile(profile);
        if (profile.overall_readiness_score !== undefined) {
          setReadinessScore(profile.overall_readiness_score);
        }
        if (profile.github_username && !profile.last_github_sync_at && !autoSyncedRef.current) {
          autoSyncedRef.current = true;
          api.syncGitHubPRs().then((res) => {
            if (res?.synced > 0) {
              api.getContributions().then(setContributions).catch(() => {});
            }
          }).catch(() => {});
        }
      }
      setUnreadNotifications(notifs.length);
      fireDesktopAlertIfNew(notifs);
      setContributions(contribs);
      setOrganizations(orgs);
      setIssues(issueList);
      setOllamaActive(Boolean(aiStatus?.ai_status?.ollama_active || browserOllama.active));
    } catch (err) {
      console.error('Error refreshing core state:', err);
    }
  }, [fireDesktopAlertIfNew]);

  useEffect(() => {
    const token = getAuthToken();
    if (!token) {
      setIsAuthenticated(false);
      setAuthChecking(false);
      return;
    }
    api
      .getMe()
      .then((user) => {
        setUserProfile(user);
        setIsAuthenticated(true);
      })
      .catch(() => {
        setAuthToken(null);
        setIsAuthenticated(false);
      })
      .finally(() => setAuthChecking(false));
  }, []);

  useEffect(() => {
    const onUnauthorized = () => {
      setUserProfile(null);
      setIsAuthenticated(false);
    };
    window.addEventListener('gn:unauthorized', onUnauthorized);
    return () => window.removeEventListener('gn:unauthorized', onUnauthorized);
  }, []);

  useEffect(() => {
    if (isAuthenticated) {
      refreshCoreState();
    }
  }, [isAuthenticated, refreshCoreState]);

  useEffect(() => {
    if (!isAuthenticated) return;
    const timer = window.setInterval(refreshCoreState, 60000);
    return () => window.clearInterval(timer);
  }, [isAuthenticated, refreshCoreState]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const tag = (document.activeElement as HTMLElement | null)?.tagName;
      const isTyping = tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT';
      if ((e.ctrlKey && e.key.toLowerCase() === 'k') || (e.key === '/' && !isTyping)) {
        e.preventDefault();
        setCmdOpen((v) => !v);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  const handleToggleDesktopAlerts = async () => {
    if (typeof window === 'undefined' || !('Notification' in window)) {
      showToast('Browser notifications are not supported in this browser.', true);
      return;
    }
    if (Notification.permission === 'granted') {
      setDesktopAlertsEnabled((prev) => !prev);
      showToast(!desktopAlertsEnabled ? 'Desktop notifications enabled' : 'Desktop notifications muted');
      return;
    }
    const perm = await Notification.requestPermission();
    if (perm === 'granted') {
      setDesktopAlertsEnabled(true);
      showToast('Desktop notifications enabled for PR CI & Merge alerts');
      new Notification('GSoC Navigator OS', {
        body: 'Live PR & Ollama CI alerts are now active on your desktop.',
      });
    } else {
      showToast('Notification permission denied in browser settings.', true);
    }
  };

  const handleGlobalSync = async () => {
    try {
      setIsSyncing(true);
      await Promise.all([api.triggerCheck(), api.syncPRLiveStatus().catch(() => null)]);
      await refreshCoreState();
      showToast('Synchronized GitHub PR Sentinel & GSoC Monitors');
    } catch (err: any) {
      showToast(err?.message || 'Synchronization failed', true);
    } finally {
      setIsSyncing(false);
    }
  };

  const getViewTitle = () => {
    switch (currentView) {
      case 'overview':
        return 'Command Center';
      case 'gsoc-intel':
        return 'GSoC Intelligence';
      case 'organizations':
        return 'Organizations';
      case 'repositories':
        return 'Repositories';
      case 'contributions':
        return 'Live PR Sentinel';
      case 'issues':
        return 'Issue Explorer';
      case 'mentor':
        return 'Contribution Mentor';
      case 'prs':
        return 'PR Quality Reviewer';
      case 'skills':
        return 'Skill Profile';
      case 'project-ideas':
        return 'Project Ideas';
      case 'proposals':
        return 'Proposal Studio';
      case 'timeline':
        return 'Timeline & Deadlines';
      case 'notifications':
        return 'Notifications';
      case 'settings':
        return 'Settings';
      case 'settings':
        return 'Settings';
      case 'admin':
        return 'Admin Diagnostics';
      default:
        return 'GSoC Navigator OS';
    }
  };

  const handleLogout = () => {
    setAuthToken(null);
    setUserProfile(null);
    setContributions([]);
    autoSyncedRef.current = false;
    setCurrentView('overview');
    setIsAuthenticated(false);
  };

  if (authChecking) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[var(--canvas)] text-sm text-[var(--ink-muted)]">
        Restoring your workspace...
      </div>
    );
  }

  if (!isAuthenticated) {
    return (
      <AuthView
        onAuthenticated={(user) => {
          setUserProfile(user);
          setIsAuthenticated(true);
          setCurrentView('overview');
        }}
      />
    );
  }

  if (userProfile && userProfile.onboarding_completed === false) {
    return (
      <OnboardingView
        user={userProfile}
        onCompleted={(updatedUser) => {
          setUserProfile(updatedUser);
          setCurrentView('organizations');
          refreshCoreState();
        }}
      />
    );
  }

  return (
    <div className="flex min-h-screen flex-col bg-[var(--canvas)] text-[var(--ink)] lg:flex-row">
      {sidebarOpen && (
        <Sidebar
          currentView={currentView}
          onSelectView={setCurrentView}
          unreadCount={unreadNotifications}
          prCount={contributions.length}
          orgCount={organizations.filter((o) => o.is_shortlisted).length}
          theme={theme}
          onToggleTheme={() => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))}
          onCollapse={() => setSidebarOpen(false)}
          userName={userProfile?.name || 'Contributor'}
          userMeta={
            userProfile
              ? `${userProfile.university || 'GSoC 2027'} · '${String(userProfile.graduation_year || 2027).slice(-2)}`
              : 'GSoC 2027'
          }
          readinessScore={readinessScore}
          isAdmin={Boolean(userProfile?.is_admin)}
          onLogout={handleLogout}
        />
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <Header
          title={getViewTitle()}
          readinessScore={readinessScore}
          isSyncing={isSyncing}
          sidebarOpen={sidebarOpen}
          unreadNotifications={unreadNotifications}
          ollamaActive={ollamaActive}
          desktopAlertsEnabled={desktopAlertsEnabled}
          onOpenSidebar={() => setSidebarOpen(true)}
          onOpenCommandPalette={() => setCmdOpen(true)}
          onOpenCopilot={() => setCopilotOpen(true)}
          onToggleDesktopAlerts={handleToggleDesktopAlerts}
          onRefresh={handleGlobalSync}
          onOpenNotifications={() => setCurrentView('notifications')}
        />

        <main className="mx-auto w-full max-w-[1460px] flex-1 p-5 sm:p-6">
          {currentView === 'overview' && (
            <OverviewView
              onNavigate={setCurrentView}
              onOpenCopilot={() => setCopilotOpen(true)}
              showToast={showToast}
            />
          )}
          {currentView === 'gsoc-intel' && <GSoCIntelligenceView />}
          {currentView === 'organizations' && (
            <OrganizationsView onNavigate={setCurrentView} showToast={showToast} />
          )}
          {currentView === 'repositories' && <RepositoriesView />}
          {currentView === 'contributions' && <ContributionsView showToast={showToast} />}
          {currentView === 'issues' && (
            <IssueExplorerView
              onStartCoaching={(issueId) => {
                setActiveCoachingIssueId(issueId);
                setCurrentView('mentor');
              }}
            />
          )}
          {currentView === 'mentor' && (
            <ContributionMentorView activeIssueId={activeCoachingIssueId} showToast={showToast} />
          )}
          {currentView === 'prs' && <PullRequestsView showToast={showToast} />}
          {currentView === 'skills' && <SkillDevelopmentView />}
          {currentView === 'project-ideas' && <ProjectIdeasView onNavigate={setCurrentView} />}
          {currentView === 'proposals' && <ProposalStudioView showToast={showToast} />}
          {currentView === 'timeline' && <TimelineView />}
          {currentView === 'notifications' && (
            <NotificationsView
              showToast={showToast}
              onNavigate={setCurrentView}
              onNotificationsRead={() => setUnreadNotifications(0)}
            />
          )}
          {currentView === 'settings' && <SettingsView showToast={showToast} />}
          {currentView === 'admin' && userProfile?.is_admin && <AdminView showToast={showToast} />}
        </main>
      </div>

      <CommandPalette
        open={cmdOpen}
        onClose={() => setCmdOpen(false)}
        onSelectView={setCurrentView}
        contributions={contributions}
        organizations={organizations}
        issues={issues}
        onStartCoaching={(issueId) => {
          setActiveCoachingIssueId(issueId);
          setCurrentView('mentor');
        }}
      />

      <CopilotSheet
        open={copilotOpen}
        onClose={() => setCopilotOpen(false)}
        onNavigate={setCurrentView}
        showToast={showToast}
      />

      {/* Fluent-Apple Toast Notification */}
      <div
        role="status"
        aria-live="polite"
        className={cn(
          'fixed bottom-5 right-5 z-[110] rounded-lg border bg-[var(--surface-elevated)] px-4 py-2.5 text-[13px] font-medium shadow-xl transition-all duration-200',
          toast.error ? 'border-[var(--rose)] text-[var(--rose)]' : 'border-[var(--accent-bright)] text-[var(--ink)]',
          toast.visible ? 'translate-y-0 opacity-100' : 'pointer-events-none translate-y-6 opacity-0'
        )}
      >
        {toast.msg}
      </div>
    </div>
  );
}

export default App;
