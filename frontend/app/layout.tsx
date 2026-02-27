import type { Metadata } from "next";
import "./globals.css";
import { Sidebar } from "@/components/layout/Sidebar";
import { TopBar } from "@/components/layout/TopBar";
import { DataProvider } from "@/components/DataProvider";
import { Toaster } from "@/components/ui/sonner";

export const metadata: Metadata = {
  title: "QuantBuilder",
  description: "Automated multi-asset trading system",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="antialiased bg-background text-foreground">
        <DataProvider>
          <div className="flex h-screen overflow-hidden">
            <Sidebar />
            <div className="flex-1 flex flex-col overflow-hidden ml-16 lg:ml-56">
              <TopBar />
              <main className="flex-1 overflow-y-auto p-4 lg:p-6">
                {children}
              </main>
            </div>
          </div>
          <Toaster theme="dark" />
        </DataProvider>
      </body>
    </html>
  );
}
