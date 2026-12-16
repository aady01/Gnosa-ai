import type { Metadata } from "next";
import { Archivo, Barlow, DM_Mono } from "next/font/google";
import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import "./globals.css";
import { Providers } from "./providers";

const archivo = Archivo({
  variable: "--font-archivo",
  subsets: ["latin"],
  weight: ["700", "900"],
  style: ["normal", "italic"],
});

const barlow = Barlow({
  variable: "--font-barlow",
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
});

const dmMono = DM_Mono({
  variable: "--font-dm-mono",
  subsets: ["latin"],
  weight: ["400", "500"],
});

export const metadata: Metadata = {
  title: "Gnosa AI",
  description:
    "Interview preparation maps grounded in recent interview reports.",
};

function BrandMark() {
  return (
    <svg
      viewBox="0 0 44 30"
      aria-hidden="true"
      className="h-7 w-10 shrink-0 overflow-visible"
    >
      <path d="M10 3h30l-7 7H3z" fill="currentColor" />
      <path d="M17 11h27l-7 7H10z" fill="currentColor" />
      <path d="M10 19h27l-7 7H3z" fill="currentColor" />
      <rect x="34" y="19" width="7" height="7" fill="#ff5a1f" />
    </svg>
  );
}

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${archivo.variable} ${barlow.variable} ${dmMono.variable} h-full antialiased`}
    >
      <body className="flex min-h-full flex-col">
        <header className="sticky top-0 z-40 border-b-2 border-foreground bg-background">
          <div className="mx-auto flex max-w-[1440px] items-center justify-between gap-4 px-4 py-3 sm:px-6">
            <Link
              href="/"
              className="group flex items-center gap-3 outline-none focus-visible:ring-4 focus-visible:ring-foreground/40"
            >
              <BrandMark />
              <span className="flex flex-col leading-none">
                <span className="display text-[26px] tracking-tight">
                  Gnosa AI
                </span>
                <span className="eyebrow mt-1 hidden text-[9px] sm:block">
                  Grounded · Sourced · Personal
                </span>
              </span>
            </Link>
            <div className="flex items-center gap-2 sm:gap-4">
              <span className="eyebrow hidden text-[10px] lg:block">
                Resume × JD → Revision map
              </span>
              <Link
                href="/#analyze"
                className="group inline-flex h-10 items-center gap-2 border-2 border-foreground bg-foreground px-3 font-mono text-[11px] font-medium tracking-[0.12em] text-[#22d3e6] uppercase transition-colors hover:bg-[#ff5a1f] hover:text-foreground focus-visible:ring-4 focus-visible:ring-foreground/40 focus-visible:outline-none sm:px-4"
              >
                New analysis
                <ArrowUpRight className="size-4 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
              </Link>
            </div>
          </div>
        </header>
        <Providers>
          <div className="flex-1">{children}</div>
        </Providers>
        <footer className="border-t-2 border-foreground bg-foreground">
          <div className="mx-auto flex max-w-[1440px] flex-col gap-2 px-4 py-5 sm:flex-row sm:items-center sm:justify-between sm:px-6">
            <p className="display text-lg text-[#22d3e6]">Gnosa AI</p>
            <p className="font-mono text-[10px] tracking-[0.16em] text-[#22d3e6] uppercase">
              Every topic traced to a recent interview report.
            </p>
          </div>
        </footer>
      </body>
    </html>
  );
}
