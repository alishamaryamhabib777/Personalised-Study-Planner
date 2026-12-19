import { AppShell } from "@/components/layout/AppShell";
import { OnboardingForm } from "@/components/planner/OnboardingForm";

export default function OnboardingPage() {
  return (
    <AppShell currentPath="/dashboard">
      <OnboardingForm />
    </AppShell>
  );
}
