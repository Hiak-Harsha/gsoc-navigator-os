const API_BASE = '/api';
const TOKEN_KEY = 'gn_auth_token';

export function getAuthToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setAuthToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

export async function apiFetch<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  const token = getAuthToken();
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...((options?.headers as Record<string, string>) || {}),
  };
  if (token && !headers['Authorization']) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const response = await fetch(url, {
    ...options,
    headers,
  });

  if (!response.ok) {
    if (response.status === 401 && !endpoint.startsWith('/auth/login') && !endpoint.startsWith('/auth/register')) {
      setAuthToken(null);
      window.dispatchEvent(new CustomEvent('gn:unauthorized'));
    }
    let errorDetail = response.statusText;
    try {
      const errorJson = await response.json();
      errorDetail = errorJson.detail || errorDetail;
    } catch {}
    throw new Error(`API Error (${response.status}): ${errorDetail}`);
  }

  return response.json();
}

export const api = {
  // Authentication
  register: (data: {
    name: string;
    email: string;
    password: string;
    github_username?: string;
    university?: string;
    graduation_year?: number;
  }) => apiFetch<any>('/auth/register', { method: 'POST', body: JSON.stringify(data) }),
  login: (data: { email: string; password: string }) =>
    apiFetch<any>('/auth/login', { method: 'POST', body: JSON.stringify(data) }),
  getMe: () => apiFetch<any>('/auth/me'),

  // Admin Diagnostics
  getAdminOverview: () => apiFetch<any>('/admin/overview'),
  adminGetUserDetails: (userId: number) => apiFetch<any>(`/admin/users/${userId}`),
  adminRecalculateUser: (userId: number) => apiFetch<any>(`/admin/users/${userId}/recalculate`, { method: 'POST' }),
  adminSyncUser: (userId: number) => apiFetch<any>(`/admin/sync-user/${userId}`, { method: 'POST' }),
  adminTestAi: () => apiFetch<any>('/admin/test-ai', { method: 'POST' }),
  adminBackupDb: () => apiFetch<any>('/admin/backup-db', { method: 'POST' }),
  adminRollbackDb: (filename: string) =>
    apiFetch<any>(`/admin/rollback-db?filename=${encodeURIComponent(filename)}`, { method: 'POST' }),

  // Dashboard & Command Center
  getOverview: () => apiFetch<any>('/dashboard/overview'),
  getBriefing: () => apiFetch<any>('/dashboard/briefing'),
  getWeeklyReview: () => apiFetch<any>('/dashboard/weekly-review'),
  getContextSnapshot: () => apiFetch<any>('/dashboard/context-snapshot'),
  getAiSuggestions: () => apiFetch<any>('/dashboard/ai-suggestions'),
  askAiCopilot: (question: string, history?: Array<{ role: string; content: string }>) =>
    apiFetch<any>('/dashboard/ai-chat', {
      method: 'POST',
      body: JSON.stringify({ question, history: history || [] }),
    }),
  getTasks: () => apiFetch<any[]>('/dashboard/tasks'),
  updateTaskStatus: (id: number, status: string) =>
    apiFetch<any>(`/dashboard/tasks/${id}/status?status=${status}`, { method: 'POST' }),

  // System & AI Status
  getAiStatus: () => apiFetch<any>('/system/ai-status'),

  // User Profile & Living Skills
  getProfile: () => apiFetch<any>('/profile'),
  updateProfile: (data: any) => apiFetch<any>('/profile', { method: 'PUT', body: JSON.stringify(data) }),
  completeOnboarding: (data: {
    preferred_languages: string[];
    target_domains: string[];
    gsoc_goal: string;
    weekly_hours: number;
    experience_level: string;
    github_username?: string;
    interests?: string;
  }) => apiFetch<any>('/profile/onboarding', { method: 'POST', body: JSON.stringify(data) }),
  addSkill: (data: any) => apiFetch<any>('/profile/skills', { method: 'POST', body: JSON.stringify(data) }),

  // GSoC Intelligence & Timeline
  getEligibility: () => apiFetch<any>('/gsoc/eligibility'),
  getTimeline: () => apiFetch<any[]>('/gsoc/timeline'),
  getResources: () => apiFetch<any[]>('/gsoc/resources'),

  // Organizations
  getOrganizations: () => apiFetch<any[]>('/organizations'),
  toggleShortlist: (id: number) => apiFetch<any>(`/organizations/${id}/shortlist`, { method: 'POST' }),
  compareOrganizations: (ids: number[]) =>
    apiFetch<any[]>('/organizations/compare', { method: 'POST', body: JSON.stringify({ org_ids: ids }) }),

  // Repositories
  getRepository: (id: number) => apiFetch<any>(`/repositories/${id}`),
  getRepositoryTree: (id: number) => apiFetch<any>(`/repositories/${id}/tree`),

  // Issues & Bug Classifier
  getIssues: (params?: { category?: string; severity?: string; difficulty?: string }) => {
    const q = new URLSearchParams(params as any).toString();
    return apiFetch<any[]>(`/issues${q ? `?${q}` : ''}`);
  },
  syncIssues: (repoId: number) => apiFetch<any>(`/issues/sync/${repoId}`, { method: 'POST' }),

  // Coaching Workflow (8 steps)
  startCoaching: (issueId: number, mode: string = 'mentor') =>
    apiFetch<any>('/coaching/start', { method: 'POST', body: JSON.stringify({ issue_id: issueId, mode }) }),
  getCoachingSession: (sessionId: number) => apiFetch<any>(`/coaching/${sessionId}`),
  updateCoachingStep: (sessionId: number, data: any) =>
    apiFetch<any>(`/coaching/${sessionId}/step`, { method: 'POST', body: JSON.stringify(data) }),

  // Contributions & PR Intelligence
  getContributions: () => apiFetch<any[]>('/contributions'),
  syncGitHubPRs: () => apiFetch<any>('/contributions/sync-github', { method: 'POST' }),
  getPRLiveStatus: () => apiFetch<any[]>('/contributions/live-status'),
  syncPRLiveStatus: () => apiFetch<any>('/contributions/sync-live-status', { method: 'POST' }),
  auditPR: (data: { pr_number: number; repository_id: number; diff_or_code: string }) =>
    apiFetch<any>('/contributions/audit-pr', { method: 'POST', body: JSON.stringify(data) }),
  logFeedback: (id: number, feedback: string, newStatus: string) =>
    apiFetch<any>(
      `/contributions/${id}/feedback?feedback_text=${encodeURIComponent(feedback)}&new_status=${encodeURIComponent(newStatus)}`,
      { method: 'POST' }
    ),

  // Proposals
  getProposals: () => apiFetch<any[]>('/proposals'),
  getProposal: (id: number) => apiFetch<any>(`/proposals/${id}`),
  createProposal: (data: any) => apiFetch<any>('/proposals', { method: 'POST', body: JSON.stringify(data) }),
  updateProposal: (id: number, data: any) =>
    apiFetch<any>(`/proposals/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  auditProposal: (id: number) => apiFetch<any>(`/proposals/${id}/audit`, { method: 'POST' }),

  // Monitoring & Notifications
  getSources: () => apiFetch<any[]>('/monitoring/sources'),
  triggerCheck: () => apiFetch<any>('/monitoring/check', { method: 'POST' }),
  getNotifications: (unreadOnly: boolean = false) =>
    apiFetch<any[]>(`/monitoring/notifications?unread_only=${unreadOnly}`),
  markNotificationRead: (id: number) =>
    apiFetch<any>(`/monitoring/notifications/${id}/read`, { method: 'PUT' }),
  markAllNotificationsRead: () =>
    apiFetch<any>('/monitoring/notifications/read-all', { method: 'PUT' }),

  // OpenSource Pulse Integration
  getPulseSignals: (minUrgency: string = 'medium', limit: number = 20) =>
    apiFetch<any>(`/monitoring/pulse/signals?min_urgency=${encodeURIComponent(minUrgency)}&limit=${limit}`),
  getPulseOpportunities: (limit: number = 20) =>
    apiFetch<any[]>(`/monitoring/pulse/opportunities?limit=${limit}`),
  syncPulse: () => apiFetch<any>('/monitoring/pulse/sync', { method: 'POST' }),
};
