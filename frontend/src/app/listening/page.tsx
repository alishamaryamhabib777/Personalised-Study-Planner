import { Suspense } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { ListeningPractice } from "@/components/m1/ListeningPractice";

// Open a planned task with /listening?content=<content_id>&task=<plan task id>
export default function ListeningPage() {
  return (
    <AppShell currentPath="/listening">
      <div className="m1-page">
        <Suspense>
          <ListeningPractice />
        </Suspense>
      </div>
    </AppShell>
  );
}
