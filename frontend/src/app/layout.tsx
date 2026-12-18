import type { Metadata } from "next";
import type { ReactNode } from "react";
import "@/components/ui/ui.css";

export const metadata: Metadata = { title: "Fenzo IELTS" };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body style={{ margin: 0 }}>{children}</body>
    </html>
  );
}
