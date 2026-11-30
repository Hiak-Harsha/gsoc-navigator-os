import React, { useState } from 'react';
import { api, setAuthToken } from '../api/client';
import { Button } from '../components/ui/Button';
import { GitBranch, Lock, Mail, User as UserIcon, GraduationCap, Sparkles } from 'lucide-react';

interface AuthViewProps {
  onAuthenticated: (user: any) => void;
}

export const AuthView: React.FC<AuthViewProps> = ({ onAuthenticated }) => {
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [githubUsername, setGithubUsername] = useState('');
  const [university, setUniversity] = useState('');
  const [graduationYear, setGraduationYear] = useState(2027);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res =
        mode === 'login'
          ? await api.login({ email, password })
          : await api.register({
              name,
              email,
              password,
              github_username: githubUsername.trim() || undefined,
              university: university.trim(),
              graduation_year: Number(graduationYear) || 2027,
            });
      setAuthToken(res.access_token);
      onAuthenticated(res.user);
    } catch (err: any) {
      setError(err?.message?.replace(/^API Error \(\d+\):\s*/, '') || 'Authentication failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-[var(--canvas)] p-4 text-[var(--ink)]">
      <div className="w-full max-w-md rounded-2xl border bg-[var(--surface)] p-7 shadow-apple">
        <div className="mb-6 flex items-center gap-3">
          <div
            className="grid h-10 w-10 shrink-0 grid-cols-2 gap-0.5 rounded-xl border bg-[var(--surface-elevated)] p-2"
            aria-hidden="true"
          >
            <span className="rounded-[2px] bg-[#D13438]" />
            <span className="rounded-[2px] bg-[#107C10]" />
            <span className="rounded-[2px] bg-[#0067B8]" />
            <span className="rounded-[2px] bg-[#FFB900]" />
          </div>
          <div>
            <h1 className="text-lg font-semibold tracking-tight">GSoC Navigator OS 2027</h1>
            <p className="text-xs text-[var(--ink-muted)]">
              Your personal open-source &amp; GSoC preparation workspace
            </p>
          </div>
        </div>

        <div className="mb-5 grid grid-cols-2 gap-1.5 rounded-xl border bg-[var(--canvas)] p-1">
          <button
            type="button"
            onClick={() => {
              setMode('login');
              setError('');
            }}
            className={`rounded-lg py-2 text-xs font-semibold transition cursor-pointer ${
              mode === 'login'
                ? 'bg-[var(--surface)] text-[var(--ink)] shadow-apple'
                : 'text-[var(--ink-muted)] hover:text-[var(--ink)]'
            }`}
          >
            Sign In
          </button>
          <button
            type="button"
            onClick={() => {
              setMode('register');
              setError('');
            }}
            className={`rounded-lg py-2 text-xs font-semibold transition cursor-pointer ${
              mode === 'register'
                ? 'bg-[var(--surface)] text-[var(--ink)] shadow-apple'
                : 'text-[var(--ink-muted)] hover:text-[var(--ink)]'
            }`}
          >
            Create Account
          </button>
        </div>

        {error && (
          <div className="mb-4 rounded-xl border border-red-500/30 bg-red-500/10 px-3.5 py-2.5 text-xs text-red-500">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-3.5">
          {mode === 'register' && (
            <div>
              <label className="mb-1 block text-xs font-medium text-[var(--ink-secondary)]">Full Name</label>
              <div className="relative">
                <UserIcon className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-[var(--ink-muted)]" />
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Alex Johnson"
                  className="w-full rounded-xl border bg-[var(--canvas)] py-2 pl-9 pr-3 text-sm outline-none focus:border-[var(--accent)]"
                />
              </div>
            </div>
          )}

          <div>
            <label className="mb-1 block text-xs font-medium text-[var(--ink-secondary)]">Email</label>
            <div className="relative">
              <Mail className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-[var(--ink-muted)]" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="w-full rounded-xl border bg-[var(--canvas)] py-2 pl-9 pr-3 text-sm outline-none focus:border-[var(--accent)]"
              />
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-[var(--ink-secondary)]">Password</label>
            <div className="relative">
              <Lock className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-[var(--ink-muted)]" />
              <input
                type="password"
                required
                minLength={6}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full rounded-xl border bg-[var(--canvas)] py-2 pl-9 pr-3 text-sm outline-none focus:border-[var(--accent)]"
              />
            </div>
          </div>

          {mode === 'register' && (
            <>
              <div>
                <label className="mb-1 block text-xs font-medium text-[var(--ink-secondary)]">
                  GitHub Username <span className="text-[var(--ink-muted)]">(syncs your PRs automatically)</span>
                </label>
                <div className="relative">
                  <GitBranch className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-[var(--ink-muted)]" />
                  <input
                    type="text"
                    value={githubUsername}
                    onChange={(e) => setGithubUsername(e.target.value)}
                    placeholder="your-github-handle"
                    className="w-full rounded-xl border bg-[var(--canvas)] py-2 pl-9 pr-3 text-sm outline-none focus:border-[var(--accent)]"
                  />
                </div>
              </div>

              <div className="grid grid-cols-3 gap-2.5">
                <div className="col-span-2">
                  <label className="mb-1 block text-xs font-medium text-[var(--ink-secondary)]">University</label>
                  <div className="relative">
                    <GraduationCap className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-[var(--ink-muted)]" />
                    <input
                      type="text"
                      value={university}
                      onChange={(e) => setUniversity(e.target.value)}
                      placeholder="Your University"
                      className="w-full rounded-xl border bg-[var(--canvas)] py-2 pl-9 pr-3 text-sm outline-none focus:border-[var(--accent)]"
                    />
                  </div>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-[var(--ink-secondary)]">Grad Year</label>
                  <input
                    type="number"
                    min={2024}
                    max={2035}
                    value={graduationYear}
                    onChange={(e) => setGraduationYear(Number(e.target.value))}
                    className="w-full rounded-xl border bg-[var(--canvas)] px-3 py-2 text-sm outline-none focus:border-[var(--accent)]"
                  />
                </div>
              </div>
            </>
          )}

          <Button type="submit" disabled={loading} className="w-full justify-center py-2.5">
            <Sparkles className="mr-1.5 h-4 w-4" />
            {loading
              ? 'Please wait...'
              : mode === 'login'
              ? 'Sign In to Workspace'
              : 'Create My GSoC Workspace'}
          </Button>
        </form>
      </div>
    </div>
  );
};
