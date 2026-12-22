import Link from "next/link";
import type { ReactNode } from "react";
import type { SkillId } from "@/components/ui";
import { AccountMenu } from "./AccountMenu";
import { RequestProgress } from "./RequestProgress";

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

/** The four skills, in exam order, with a one-line description for the home page. */
export const SKILL_PAGES: { skill: SkillId; href: string; label: string; text: string }[] = [
  { skill: "reading", href: "/reading", label: "Reading", text: "Passages with five question types, marked instantly." },
  { skill: "listening", href: "/listening", label: "Listening", text: "Conversations and lectures with recorded voices." },
  { skill: "writing", href: "/writing", label: "Writing", text: "Task 1 charts and Task 2 essays, scored on four criteria." },
  { skill: "speaking", href: "/speaking", label: "Speaking", text: "Parts 1 to 3 with spoken answers and a band estimate." },
];

export function AppShell({ children, nav = DEFAULT_NAV, currentPath }: AppShellProps) {
  return (
    <div className="ui-shell">
      <header className="ui-shell__header">
        <div className="ui-shell__bar">
          <Link href="/" className="ui-shell__brand">
            Fenzo IELTS
          </Link>
          <nav className="ui-shell__nav" aria-label="Main">
            {nav.map((item) => (
              <Link key={item.href} href={item.href} aria-current={currentPath === item.href ? "page" : undefined}>
                {item.label}
              </Link>
            ))}
          </nav>
          <AccountMenu />
        </div>
        <RequestProgress />
      </header>
      <main className="ui-shell__main">{children}</main>
    </div>
  );
}
