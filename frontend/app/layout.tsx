import type { Metadata } from "next";
import "@fontsource/ibm-plex-sans/400.css";
import "@fontsource/ibm-plex-sans/500.css";
import "@fontsource/ibm-plex-sans/600.css";
import "@fontsource/ibm-plex-mono/400.css";
import "@fontsource/ibm-plex-mono/500.css";
import { themeInitScript } from "@/lib/theme";
import { JobsProvider } from "@/lib/jobs-context";
import { UploadToast } from "@/components/upload/UploadToast";
import "./globals.css";

export const metadata: Metadata = {
  title: "Dev Desk",
  description: "Developer knowledge & ops copilot",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeInitScript }} />
      </head>
      <body className="bg-bg text-text font-sans antialiased">
        <JobsProvider>
          {children}
          <UploadToast />
        </JobsProvider>
      </body>
    </html>
  );
}
