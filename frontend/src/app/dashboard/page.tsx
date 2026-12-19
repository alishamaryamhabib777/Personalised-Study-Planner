import { AppShell } from "@/components/layout/AppShell";
import { Dashboard } from "@/components/planner/Dashboard";

export default function DashboardPage() {
  return (
    <AppShell currentPath="/dashboard">
      <Dashboard />
    </AppShell>
  );
}
