import { Suspense } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { WritingPractice } from "@/components/writing/WritingPractice";

export default function WritingPage() {
  return (
    <AppShell currentPath="/writing">
      <h1>IELTS Writing practice</h1>
      <Suspense>
        <WritingPractice />
      </Suspense>
    </AppShell>
  );
}
