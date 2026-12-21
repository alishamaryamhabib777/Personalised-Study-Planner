import Link from "next/link";
import type { ReactNode } from "react";
import { SkillMark, type SkillId } from "@/components/ui";

export interface NavItem {
  href: string;
  label: string;
}

export interface AppShellProps {
  children: ReactNode;
  nav?: NavItem[];
  /** href of the current page, to highlight it. */
  currentPath?: string;
}

export const DEFAULT_NAV: NavItem[] = [
  { href: "/dashboard", label: "Study plan" },
  { href: "/reading", label: "Reading" },
  { href: "/listening", label: "Listening" },
  { href: "/writing", label: "Writing" },
  { href: "/speaking", label: "Speaking" },
  { href: "/usage", label: "Usage" },
];

/** The four skills, in exam order, with the line shown under each skill page's header. */
export const SKILL_PAGES: { skill: SkillId; href: string; label: string; text: string }[] = [
  { skill: "reading", href: "/reading", label: "Reading", text: "Passages with five question types, marked instantly." },
  { skill: "listening", href: "/listening", label: "Listening", text: "Conversations and lectures with recorded voices." },
  { skill: "writing", href: "/writing", label: "Writing", text: "Task 1 charts and Task 2 essays, scored on four criteria." },
  { skill: "speaking", href: "/speaking", label: "Speaking", text: "Parts 1 to 3 with spoken answers and a band estimate." },
];

function skillOf(href?: string): SkillId | undefined {
  return SKILL_PAGES.find((p) => p.href === href)?.skill;
}

export function AppShell({ children, nav = DEFAULT_NAV, currentPath }: AppShellProps) {
  const current = SKILL_PAGES.find((p) => p.href === currentPath);
  return (
    <div className="ui-shell">
      <header className="ui-shell__header">
        <div className="ui-shell__bar">
          <Link href="/" className="ui-shell__brand">
            Fenzo IELTS
          </Link>
          <nav className="ui-shell__nav" aria-label="Main">
            {nav.map((item) => {
              const skill = skillOf(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  data-skill={skill}
                  aria-current={currentPath === item.href ? "page" : undefined}
                >
                  {skill ? <span className="ui-shell__dot" aria-hidden="true" /> : null}
                  {item.label}
                </Link>
              );
            })}
          </nav>
        </div>
        <div className="ui-shell__strip" aria-hidden="true">
          {SKILL_PAGES.map((p) => (
            <span key={p.skill} data-skill={p.skill} />
          ))}
        </div>
      </header>
      {current ? (
        <div className="ui-skillband" data-skill={current.skill}>
          <div className="ui-skillband__inner">
            <SkillMark skill={current.skill} />
            <span className="ui-skillband__name">{current.label}</span>
            <span className="ui-skillband__text">{current.text}</span>
          </div>
        </div>
      ) : null}
      <main className="ui-shell__main">{children}</main>
    </div>
  );
}
