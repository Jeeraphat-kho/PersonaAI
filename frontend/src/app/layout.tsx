import type { Metadata } from "next";
import "./globals.css";
import { Sidebar } from "@/components/Sidebar";

export const metadata: Metadata = {
  title: "Personal Replica — AI Chat Simulation",
  description: "Open-source localhost AI Personal Replica platform powered by KobAI",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="th" className="dark">
      <body className="bg-zinc-900 text-zinc-100 antialiased min-h-screen flex">
        <Sidebar />
        <main className="flex-1 overflow-y-auto p-6 md:p-8">{children}</main>
      </body>
    </html>
  );
}
