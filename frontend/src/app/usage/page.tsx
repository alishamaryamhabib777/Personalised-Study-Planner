import { AppShell } from "@/components/layout/AppShell";
import { UsageView } from "@/components/usage/UsageView";

export default function UsagePage() {
  return (
    <AppShell currentPath="/usage">
      <UsageView />
    </AppShell>
  );
}
