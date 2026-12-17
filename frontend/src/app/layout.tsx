import type { Metadata } from "next";
import { Inter } from "next/font/google";
import { Suspense } from "react";
import "./globals.css";
import { AppShell } from "@/components/AppShell";
import { AuthGate } from "@/components/AuthGate";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });

export const metadata: Metadata = {
  title: "Nebula — prospect intelligence & outreach",
  description: "Research-first outreach preparation with human approval on every message.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={inter.variable}>
      <body className="min-h-screen font-sans">
        <Suspense fallback={null}>
          <AppShell>
            <AuthGate>{children}</AuthGate>
          </AppShell>
        </Suspense>
      </body>
    </html>
  );
}
