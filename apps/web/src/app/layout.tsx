import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import Link from "next/link";
import "./globals.css";
import { Providers } from "./providers";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "Gnosa AI",
  description:
    "Interview preparation maps grounded in recent interview reports.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col">
        <header className="border-b">
          <div className="mx-auto max-w-5xl px-4 py-3">
            <Link href="/" className="text-lg font-semibold tracking-tight">
              Gnosa AI
            </Link>
          </div>
        </header>
        <Providers>
          <div className="mx-auto w-full max-w-5xl flex-1 px-4 py-6">
            {children}
          </div>
        </Providers>
      </body>
    </html>
  );
}
