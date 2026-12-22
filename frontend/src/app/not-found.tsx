import Link from "next/link";
import { AppShell } from "@/components/layout/AppShell";
import { Card } from "@/components/ui";

export default function NotFound() {
  return (
    <AppShell>
      <Card title="This page does not exist" className="ui-card--narrow">
        <p>The link may be old or mistyped.</p>
        <p>
          <Link href="/" className="ui-btn ui-btn--primary">
            Go to the home page
          </Link>
        </p>
      </Card>
    </AppShell>
  );
}
