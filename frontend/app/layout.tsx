import type { Metadata } from "next";
import { GeistSans } from "geist/font/sans";
import { GeistMono } from "geist/font/mono";
import { JobsProvider } from "@/lib/jobs-context";
import { UploadToast } from "@/components/upload/UploadToast";
import "./globals.css";

export const metadata: Metadata = {
  title: "Dev Desk",
  description: "Developer knowledge & ops copilot",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${GeistSans.variable} ${GeistMono.variable}`}>
      <body className="bg-[#09090b] text-zinc-50 font-sans antialiased">
        <JobsProvider>
          {children}
          <UploadToast />
        </JobsProvider>
      </body>
    </html>
  );
}
