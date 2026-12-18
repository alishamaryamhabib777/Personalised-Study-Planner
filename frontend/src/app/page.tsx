import { AppShell } from "@/components/layout/AppShell";
import { SpeakingExam } from "@/components/speaking/SpeakingExam";

export default function SpeakingPage() {
  // TODO: replace with the logged-in user's id once Syed's auth lands.
  const userId = process.env.NEXT_PUBLIC_DEV_USER_ID ?? "u_1";
  return (
    <AppShell currentPath="/speaking">
      <h1>IELTS Speaking practice</h1>
      <SpeakingExam userId={userId} />
    </AppShell>
  );
}
