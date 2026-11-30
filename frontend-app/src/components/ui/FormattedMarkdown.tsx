import React from 'react';

interface FormattedMarkdownProps {
  content: string;
  className?: string;
}

function renderInline(text: string): React.ReactNode[] {
  const tokens: React.ReactNode[] = [];
  const pattern = /(\[[^\]]+\]\(https?:\/\/[^\s)]+\)|`[^`]+`|\*\*[^*]+\*\*|https?:\/\/[^\s)<>]+)/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  let key = 0;

  while ((match = pattern.exec(text)) !== null) {
    if (match.index > lastIndex) {
      tokens.push(text.slice(lastIndex, match.index));
    }
    const token = match[0];
    if (token.startsWith('[')) {
      const linkMatch = token.match(/^\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)$/);
      if (linkMatch) {
        tokens.push(
          <a
            key={key++}
            href={linkMatch[2]}
            target="_blank"
            rel="noreferrer"
            className="text-[var(--accent-bright)] underline decoration-[var(--accent-bright)]/40 underline-offset-2 hover:opacity-80 break-all"
          >
            {linkMatch[1]}
          </a>
        );
      } else {
        tokens.push(token);
      }
    } else if (token.startsWith('`') && token.endsWith('`')) {
      tokens.push(
        <code
          key={key++}
          className="rounded border bg-[var(--input-bg)] px-1.5 py-0.5 font-mono text-[11.5px] text-[var(--ink)]"
        >
          {token.slice(1, -1)}
        </code>
      );
    } else if (token.startsWith('**') && token.endsWith('**')) {
      tokens.push(
        <strong key={key++} className="font-semibold text-[var(--ink)]">
          {token.slice(2, -2)}
        </strong>
      );
    } else if (token.startsWith('http://') || token.startsWith('https://')) {
      tokens.push(
        <a
          key={key++}
          href={token}
          target="_blank"
          rel="noreferrer"
          className="text-[var(--accent-bright)] underline decoration-[var(--accent-bright)]/40 underline-offset-2 hover:opacity-80 break-all"
        >
          {token}
        </a>
      );
    }
    lastIndex = pattern.lastIndex;
  }

  if (lastIndex < text.length) {
    tokens.push(text.slice(lastIndex));
  }
  return tokens;
}

export const FormattedMarkdown: React.FC<FormattedMarkdownProps> = ({ content, className = '' }) => {
  const normalized = (content || '').replace(/\r\n/g, '\n');
  const segments = normalized.split(/(```[\s\S]*?```)/g);

  return (
    <div className={`space-y-2.5 text-[12.5px] leading-relaxed text-[var(--ink-secondary)] ${className}`}>
      {segments.map((seg, sIdx) => {
        if (!seg.trim()) return null;

        if (seg.startsWith('```') && seg.endsWith('```')) {
          const inner = seg.slice(3, -3);
          const firstNewline = inner.indexOf('\n');
          const lang = firstNewline !== -1 ? inner.slice(0, firstNewline).trim() : '';
          const code = firstNewline !== -1 ? inner.slice(firstNewline + 1) : inner;

          return (
            <div key={sIdx} className="overflow-hidden rounded-xl border bg-[var(--input-bg)]">
              {lang && (
                <div className="border-b bg-[var(--surface)] px-3 py-1 font-mono text-[10px] uppercase tracking-wider text-[var(--ink-muted)]">
                  {lang}
                </div>
              )}
              <pre className="overflow-x-auto p-3 font-mono text-[11.5px] leading-relaxed text-[var(--ink)]">
                <code>{code.trimEnd()}</code>
              </pre>
            </div>
          );
        }

        const lines = seg.split('\n');
        return (
          <div key={sIdx} className="space-y-1.5">
            {lines.map((line, lIdx) => {
              const trimmed = line.trim();
              if (!trimmed) return <div key={lIdx} className="h-1" />;

              const hMatch = trimmed.match(/^(#{1,4})\s+(.+)$/);
              if (hMatch) {
                const level = hMatch[1].length;
                return (
                  <div
                    key={lIdx}
                    className={`font-semibold text-[var(--ink)] ${
                      level <= 2 ? 'text-[14px] pt-1' : 'text-[13px] pt-0.5'
                    }`}
                  >
                    {renderInline(hMatch[2])}
                  </div>
                );
              }

              const ulMatch = trimmed.match(/^[-*]\s+(.+)$/);
              if (ulMatch) {
                return (
                  <div key={lIdx} className="flex items-start gap-2 pl-1">
                    <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[var(--accent-bright)]" />
                    <span className="min-w-0 flex-1">{renderInline(ulMatch[1])}</span>
                  </div>
                );
              }

              return (
                <p key={lIdx} className="break-words">
                  {renderInline(line)}
                </p>
              );
            })}
          </div>
        );
      })}
    </div>
  );
};
