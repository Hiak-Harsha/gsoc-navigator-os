import React, { useState } from 'react';
import { api } from '../api/client';
import { Button } from '../components/ui/Button';
import { Check, Compass, Sparkles } from 'lucide-react';

interface OnboardingViewProps {
  user: any;
  onCompleted: (updatedUser: any) => void;
}

const LANGUAGE_OPTIONS = ['Python', 'JavaScript', 'TypeScript', 'C++', 'C', 'Java', 'Rust', 'Go', 'SQL'];
const DOMAIN_OPTIONS = [
  'Mathematics & Scientific Computing',
  'AI / ML & Data Science',
  'Web, APIs & Databases',
  'Systems, Compilers & Tooling',
  'Geospatial & Climate Science',
  'Education & Desktop Apps',
];
const GOAL_OPTIONS = [
  'Get selected for Google Summer of Code 2027',
  'Make my first merged open-source PRs',
  'Build a strong engineering portfolio for internships',
  'Become a long-term maintainer in a top org',
];

export const OnboardingView: React.FC<OnboardingViewProps> = ({ user, onCompleted }) => {
  const [languages, setLanguages] = useState<string[]>(['Python']);
  const [domains, setDomains] = useState<string[]>(['AI / ML & Data Science']);
  const [goal, setGoal] = useState(GOAL_OPTIONS[0]);
  const [weeklyHours, setWeeklyHours] = useState(12);
  const [experience, setExperience] = useState('Intermediate');
  const [githubUsername, setGithubUsername] = useState(user?.github_username || '');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const toggleItem = (list: string[], setList: (v: string[]) => void, item: string) => {
    if (list.includes(item)) {
      if (list.length > 1) setList(list.filter((x) => x !== item));
    } else {
      setList([...list, item]);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const updated = await api.completeOnboarding({
        preferred_languages: languages,
        target_domains: domains,
        gsoc_goal: goal,
        weekly_hours: Number(weeklyHours) || 10,
        experience_level: experience,
        github_username: githubUsername.trim() || undefined,
      });
      onCompleted(updated);
    } catch (err: any) {
      setError(err?.message || 'Failed to save onboarding preferences');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-[var(--canvas)] p-4 text-[var(--ink)]">
      <form
        onSubmit={handleSubmit}
        className="w-full max-w-2xl space-y-5 rounded-2xl border bg-[var(--surface)] p-6 sm:p-8 shadow-apple"
      >
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[var(--accent-soft)] text-[var(--accent-bright)]">
            <Compass className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-lg font-semibold tracking-tight">
              Welcome, {user?.name || 'Contributor'} — Personalize Your GSoC Workspace
            </h1>
            <p className="mt-0.5 text-xs text-[var(--ink-muted)]">
              Tell us what you want to build and your target stack. We&apos;ll tailor organization rankings, starter
              issues, and your GitHub PR dashboard specifically for you.
            </p>
          </div>
        </div>

        {error && (
          <div className="rounded-xl border border-red-500/30 bg-red-500/10 px-3.5 py-2 text-xs text-red-500">
            {error}
          </div>
        )}

        <div>
          <label className="mb-2 block text-xs font-semibold text-[var(--ink-secondary)]">
            1. Which programming languages do you want to contribute in?
          </label>
          <div className="flex flex-wrap gap-2">
            {LANGUAGE_OPTIONS.map((lang) => {
              const active = languages.includes(lang);
              return (
                <button
                  key={lang}
                  type="button"
                  onClick={() => toggleItem(languages, setLanguages, lang)}
                  className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition cursor-pointer ${
                    active
                      ? 'border-[var(--accent)] bg-[var(--accent-soft)] text-[var(--accent-bright)]'
                      : 'bg-[var(--canvas)] text-[var(--ink-secondary)] hover:border-[var(--border-strong)]'
                  }`}
                >
                  {active && <Check className="h-3 w-3" />}
                  {lang}
                </button>
              );
            })}
          </div>
        </div>

        <div>
          <label className="mb-2 block text-xs font-semibold text-[var(--ink-secondary)]">
            2. What type of organizations interest you most?
          </label>
          <div className="grid gap-2 sm:grid-cols-2">
            {DOMAIN_OPTIONS.map((dom) => {
              const active = domains.includes(dom);
              return (
                <button
                  key={dom}
                  type="button"
                  onClick={() => toggleItem(domains, setDomains, dom)}
                  className={`flex items-center justify-between rounded-xl border px-3 py-2 text-left text-xs font-medium transition cursor-pointer ${
                    active
                      ? 'border-[var(--accent)] bg-[var(--accent-soft)] text-[var(--accent-bright)]'
                      : 'bg-[var(--canvas)] text-[var(--ink-secondary)] hover:border-[var(--border-strong)]'
                  }`}
                >
                  <span>{dom}</span>
                  {active && <Check className="h-3.5 w-3.5 shrink-0" />}
                </button>
              );
            })}
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1.5 block text-xs font-semibold text-[var(--ink-secondary)]">
              3. Primary Goal
            </label>
            <select
              value={goal}
              onChange={(e) => setGoal(e.target.value)}
              className="w-full rounded-xl border bg-[var(--canvas)] px-3 py-2 text-xs outline-none focus:border-[var(--accent)]"
            >
              {GOAL_OPTIONS.map((g) => (
                <option key={g} value={g}>
                  {g}
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-2.5">
            <div>
              <label className="mb-1.5 block text-xs font-semibold text-[var(--ink-secondary)]">
                Experience
              </label>
              <select
                value={experience}
                onChange={(e) => setExperience(e.target.value)}
                className="w-full rounded-xl border bg-[var(--canvas)] px-3 py-2 text-xs outline-none focus:border-[var(--accent)]"
              >
                <option value="Beginner">Beginner</option>
                <option value="Intermediate">Intermediate</option>
                <option value="Advanced">Advanced</option>
              </select>
            </div>
            <div>
              <label className="mb-1.5 block text-xs font-semibold text-[var(--ink-secondary)]">
                Hours / Week
              </label>
              <input
                type="number"
                min={2}
                max={60}
                value={weeklyHours}
                onChange={(e) => setWeeklyHours(Number(e.target.value))}
                className="w-full rounded-xl border bg-[var(--canvas)] px-3 py-2 text-xs outline-none focus:border-[var(--accent)]"
              />
            </div>
          </div>
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-semibold text-[var(--ink-secondary)]">
            4. GitHub Username (auto-syncs your PRs &amp; contributions)
          </label>
          <input
            type="text"
            value={githubUsername}
            onChange={(e) => setGithubUsername(e.target.value)}
            placeholder="your-github-handle"
            className="w-full rounded-xl border bg-[var(--canvas)] px-3 py-2 text-xs outline-none focus:border-[var(--accent)]"
          />
        </div>

        <Button type="submit" disabled={submitting} className="w-full justify-center py-2.5">
          <Sparkles className="mr-1.5 h-4 w-4" />
          {submitting ? 'Personalizing Your Workspace...' : 'Tailor My Organizations, Issues & Dashboard'}
        </Button>
      </form>
    </div>
  );
};
