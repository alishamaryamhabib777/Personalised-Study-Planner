import Link from "next/link";
import { AppShell } from "@/components/layout/AppShell";
import "./home.css";

const PRACTICE = [
  { href: "/reading", label: "Reading", text: "Passages with five question types, marked instantly." },
  { href: "/listening", label: "Listening", text: "Conversations and lectures with recorded voices." },
  { href: "/writing", label: "Writing", text: "Task 1 charts and Task 2 essays, scored on four criteria." },
  { href: "/speaking", label: "Speaking", text: "Parts 1 to 3 with spoken answers and a band estimate." },
];

export default function HomePage() {
  return (
    <AppShell currentPath="/">
      <h1>IELTS practice</h1>
      <p className="home-intro">
        Follow your <Link href="/dashboard">study plan</Link>, or choose a skill to practise.
      </p>
      <ul className="home-skills">
        {PRACTICE.map((p) => (
          <li key={p.href}>
            <Link href={p.href} className="home-skill">
              <strong>{p.label}</strong>
              <span>{p.text}</span>
            </Link>
          </li>
        ))}
      </ul>
    </AppShell>
  );
}
