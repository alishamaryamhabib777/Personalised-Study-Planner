import Link from "next/link";
import { AppShell } from "@/components/layout/AppShell";
import { Card } from "@/components/ui";

const PRACTICE = [
  { href: "/reading", label: "Reading" },
  { href: "/listening", label: "Listening" },
  { href: "/writing", label: "Writing" },
  { href: "/speaking", label: "Speaking" },
];

export default function HomePage() {
  return (
    <AppShell currentPath="/">
      <h1>IELTS practice</h1>
      <Card title="Choose a skill">
        <ul>
          {PRACTICE.map((p) => (
            <li key={p.href}>
              <Link href={p.href}>{p.label}</Link>
            </li>
          ))}
        </ul>
      </Card>
    </AppShell>
  );
}
