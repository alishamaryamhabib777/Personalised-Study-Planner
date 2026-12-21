import Link from "next/link";
import { AppShell, SKILL_PAGES } from "@/components/layout/AppShell";
import { SkillIcon } from "@/components/ui";
import "./home.css";

export default function HomePage() {
  return (
    <AppShell currentPath="/">
      <div className="home-head">
        <div>
          <h1>IELTS practice</h1>
          <p className="home-intro">Follow your study plan, or choose a skill to practise.</p>
        </div>
        <Link href="/dashboard" className="ui-btn ui-btn--primary ui-btn--lg">
          Open my study plan
        </Link>
      </div>
      <ul className="home-skills">
        {SKILL_PAGES.map((p) => (
          <li key={p.href}>
            <Link href={p.href} className="home-skill" data-skill={p.skill}>
              <span className="home-skill__icon">
                <SkillIcon skill={p.skill} />
              </span>
              <span className="home-skill__name">{p.label}</span>
              <span className="home-skill__text">{p.text}</span>
              <svg className="home-skill__go" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d="M5 12h14M13 6l6 6-6 6" />
              </svg>
            </Link>
          </li>
        ))}
      </ul>
    </AppShell>
  );
}
