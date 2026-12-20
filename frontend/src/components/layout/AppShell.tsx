import Link from "next/link";
import type { ReactNode } from "react";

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
  { href: "/dashboard", label: "Dashboard" },
  { href: "/reading", label: "Reading" },
  { href: "/listening", label: "Listening" },
  { href: "/writing", label: "Writing" },
  { href: "/speaking", label: "Speaking" },
  { href: "/usage", label: "Usage" },
];

export function AppShell({ children, nav = DEFAULT_NAV, currentPath }: AppShellProps) {
  return (
    <div className="ui-shell">
      <header className="ui-shell__header">
        <span className="ui-shell__brand">Fenzo IELTS</span>
        <nav className="ui-shell__nav" aria-label="Main">
          {nav.map((item) => (
            <Link key={item.href} href={item.href} aria-current={currentPath === item.href ? "page" : undefined}>
              {item.label}
            </Link>
          ))}
        </nav>
      </header>
      <main className="ui-shell__main">{children}</main>
    </div>
  );
}
