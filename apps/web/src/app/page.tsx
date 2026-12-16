import { ArrowDown, ArrowUpRight, ShieldCheck } from "lucide-react";

import { NewAnalysisForm } from "@/components/new-analysis-form";

const PIPELINE = [
  ["01", "Parse inputs", "Resume + job description"],
  ["02", "Gap analysis", "Skills, keywords, bullets"],
  ["03", "Research", "Recent interview reports"],
  ["04", "Infer topics", "Likely interview topics"],
  ["05", "Build map", "Prioritised study plan"],
  ["06", "Verify", "Evidence and sources"],
] as const;

const GLOSSARY = [
  {
    term: "Revision map",
    body: "A topic-by-topic study plan built from your resume and the role, ordered by what removes the most uncertainty.",
  },
  {
    term: "Evidence count",
    body: "How many recent interview reports mention a topic or question. Every practice question links to its source.",
  },
  {
    term: "Level band",
    body: "The seniority band used to filter reports: intern, new grad, mid, senior, or staff+. Auto-detected when left blank.",
  },
  {
    term: "Recency",
    body: "Interview reports are filtered by recency before topics are scored. Undated reports are kept, flagged, and down-weighted.",
  },
  {
    term: "Resume feedback",
    body: "Skill matches, ATS keyword gaps, and suggested bullet rewrites drawn from the gap between your resume and the role.",
  },
] as const;

const DELIVERABLES = [
  {
    title: "Prioritised revision map",
    body: "Topics grouped by category, scored by priority, and sized in estimated hours so you know exactly what to study next.",
  },
  {
    title: "Evidence with sources",
    body: "Practice questions trace back to a real interview report and source URL. Curated resources sit beside each topic.",
  },
  {
    title: "Resume feedback",
    body: "See matched skills, missing ATS keywords, and concrete bullet suggestions tied to the job description.",
  },
] as const;

export default function Home() {
  return (
    <main className="overflow-x-clip">
      <section className="relative border-b-2 border-foreground">
        <div
          aria-hidden="true"
          className="halftone pointer-events-none absolute right-0 bottom-0 left-0 h-14 opacity-50"
        />
        <div className="mx-auto max-w-[1440px] px-4 pt-8 pb-12 sm:px-6 sm:pt-12 sm:pb-16">
          <div className="relative">
            <div className="animate-rise slab relative -mx-1 px-5 py-7 shadow-[9px_9px_0_#111] sm:-mx-3 sm:px-10 sm:py-12">
              <h1 className="display text-[13.2vw] leading-[0.82] sm:text-[clamp(4rem,8.4vw,9rem)]">
                Stop guessing.
                <br />
                Start studying.
              </h1>
            </div>
            <div className="hard-shadow-sm relative z-10 mt-5 ml-auto w-full max-w-sm border-2 border-foreground bg-background p-4 sm:-mt-8 sm:mr-8">
              <p className="eyebrow">Revision map</p>
              <p className="mt-2 text-sm leading-snug">
                One resume plus one job description becomes a focused study
                plan, grounded in recent interview reports.
              </p>
            </div>
          </div>
        </div>
      </section>

      <div className="mx-auto grid max-w-[1440px] gap-10 px-4 py-10 sm:px-6 lg:grid-cols-[minmax(0,1fr)_320px] lg:gap-12 lg:py-14">
        <div className="min-w-0 space-y-16">
          <section className="grid gap-8 md:grid-cols-3">
            <div className="border-t-2 border-foreground pt-4 md:col-span-1">
              <p className="display text-3xl leading-[0.9] sm:text-4xl">
                Most prep is a wall of everything.
              </p>
              <p className="mt-4 text-base leading-relaxed">
                Gnosa shows what to study next and why, with sources you can
                open and verify.
              </p>
            </div>
            <div className="space-y-4 text-base leading-relaxed md:col-span-2 md:columns-2 md:gap-8 [&>p]:break-inside-avoid">
              <p>
                <span className="display float-left mr-2 bg-[#ff5a1f] px-2 pt-1 text-6xl leading-none">
                  U
                </span>
                pload your resume and a job description. Gnosa compares them,
                pulls matching skills and gaps, then searches recent interview
                reports for the company, role family, and level band you picked.
              </p>
              <p>
                A six-stage pipeline turns that evidence into a revision map:
                topics grouped by category, practice questions linked to their
                source, estimated hours, and resume feedback you can act on
                today.
              </p>
              <p className="font-display text-xl leading-tight font-bold uppercase">
                Every topic has a reason. Every question has a source.
              </p>
            </div>
          </section>

          <section
            aria-label="Pipeline overview"
            className="relative border-2 border-foreground bg-foreground p-4 font-mono text-[#22d3e6] shadow-[7px_7px_0_#ff5a1f] sm:p-6"
          >
            <div className="flex flex-wrap items-center justify-between gap-2 border-b-2 border-[#22d3e6]/40 pb-3">
              <p className="text-[11px] tracking-[0.16em] uppercase">
                $ gnosa pipeline
              </p>
              <p className="text-[11px] tracking-[0.16em] text-[#ff5a1f] uppercase">
                6 stages · one map
              </p>
            </div>
            <ol className="mt-4 grid gap-x-8 gap-y-2 text-xs sm:grid-cols-2">
              {PIPELINE.map(([number, label, detail]) => (
                <li
                  key={number}
                  className="flex items-baseline justify-between gap-3 border-b border-[#22d3e6]/20 pb-2 last:border-b-0"
                >
                  <span className="flex items-baseline gap-3">
                    <span className="text-[#ff5a1f]">{number}</span>
                    <span className="text-sm font-medium">{label}</span>
                  </span>
                  <span className="text-right text-[10px] tracking-[0.08em] text-[#22d3e6]/70 uppercase">
                    {detail}
                  </span>
                </li>
              ))}
            </ol>
          </section>

          <section id="analyze" className="scroll-mt-24 space-y-5">
            <div className="flex flex-wrap items-end justify-between gap-3">
              <div className="slab-tilt inline-block border-2 border-foreground bg-[#ff5a1f] px-4 py-2 shadow-[5px_5px_0_#111] sm:px-6 sm:py-3">
                <h2 className="display text-4xl sm:text-5xl">
                  Build your map.
                </h2>
              </div>
              <a
                href="#analyze"
                className="eyebrow inline-flex items-center gap-1.5 underline decoration-2 underline-offset-4"
              >
                Start below <ArrowDown className="size-3.5" />
              </a>
            </div>

            <div className="hard-shadow border-2 border-foreground bg-background">
              <NewAnalysisForm />
            </div>
          </section>

          <section className="space-y-4">
            <div className="flex items-center gap-3">
              <h2 className="display text-3xl sm:text-4xl">What you get</h2>
              <span className="h-1 flex-1 bg-foreground" />
            </div>
            <ul className="border-t-2 border-foreground">
              {DELIVERABLES.map((item) => (
                <li
                  key={item.title}
                  className="grid gap-2 border-b-2 border-foreground py-5 md:grid-cols-[minmax(0,1fr)_minmax(0,1.6fr)] md:gap-8"
                >
                  <h3 className="display text-xl sm:text-2xl">{item.title}</h3>
                  <p className="text-base leading-relaxed">{item.body}</p>
                </li>
              ))}
            </ul>
            <p className="flex items-start gap-2 font-mono text-[11px] leading-relaxed tracking-[0.04em] uppercase">
              <ShieldCheck className="mt-0.5 size-4 shrink-0" />
              Resume text is redacted before any model call. Uploaded files can
              be hard-deleted.
            </p>
          </section>
        </div>

        <aside className="lg:sticky lg:top-24 lg:self-start">
          <div className="flex items-center justify-between gap-3 border-b-2 border-foreground pb-2">
            <h2 className="display text-2xl">Glossary</h2>
            <span className="font-mono text-sm font-medium text-[#ff5a1f]">
              {"//"}
            </span>
          </div>
          <dl className="mt-3 space-y-3">
            {GLOSSARY.map((entry) => (
              <div
                key={entry.term}
                className="border-2 border-foreground bg-background p-3.5 transition-shadow hover:shadow-[4px_4px_0_#111]"
              >
                <dt className="eyebrow text-[10px] font-medium">
                  {entry.term}
                </dt>
                <dd className="mt-1.5 text-sm leading-relaxed">{entry.body}</dd>
              </div>
            ))}
          </dl>
          <a
            href="#analyze"
            className="group mt-4 flex items-center justify-between gap-3 border-2 border-foreground bg-foreground p-3.5 font-mono text-[11px] tracking-[0.12em] text-[#22d3e6] uppercase transition-colors hover:bg-[#ff5a1f] hover:text-foreground"
          >
            Ready? Build your map
            <ArrowUpRight className="size-4 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
          </a>
        </aside>
      </div>
    </main>
  );
}
