import { Suspense } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { ReadingPractice } from "@/components/m1/ReadingPractice";

// Open a planned task with /reading?content=<content_id>&task=<plan task id>
export default function ReadingPage() {
  return (
    <AppShell currentPath="/reading">
      <div className="m1-page">
        <Suspense>
          <ReadingPractice />
        </Suspense>
      </div>
    </AppShell>
  );
}
