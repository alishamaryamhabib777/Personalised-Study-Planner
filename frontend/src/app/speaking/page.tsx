import { Suspense } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { SpeakingExam } from "@/components/speaking/SpeakingExam";

export default function SpeakingPage() {
  return (
    <AppShell currentPath="/speaking">
      <h1>IELTS Speaking practice</h1>
      <Suspense>
        <SpeakingExam />
      </Suspense>
    </AppShell>
  );
}
