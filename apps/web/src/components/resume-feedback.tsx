"use client";

import { Badge } from "@/components/ui/badge";
import type { GapAnalysis } from "@/lib/api";

const FIT_VARIANT: Record<
  string,
  "default" | "secondary" | "destructive" | "outline"
> = {
  strong: "default",
  moderate: "secondary",
  weak: "destructive",
};

const STATUS_VARIANT: Record<
  string,
  "default" | "secondary" | "destructive" | "outline"
> = {
  matched: "default",
  weak: "secondary",
  missing: "destructive",
};

export function ResumeFeedback({ gap }: { gap: GapAnalysis }) {
  return (
    <div className="space-y-7">
      <section className="grid gap-0 border-2 border-foreground bg-background md:grid-cols-[auto_minmax(0,1fr)]">
        <div className="flex items-center justify-center border-b-2 border-foreground bg-[#ff5a1f] p-5 md:border-r-2 md:border-b-0 md:p-6">
          <Badge
            variant={FIT_VARIANT[gap.overall_fit] ?? "secondary"}
            className="h-auto px-3 py-2 font-display text-[11px] tracking-[0.08em]"
          >
            Fit: {gap.overall_fit}
          </Badge>
        </div>
        <div className="p-5 sm:p-6">
          <p className="eyebrow text-[10px]">Summary</p>
          <p className="mt-2 max-w-[72ch] text-base leading-relaxed sm:text-lg">
            {gap.summary}
          </p>
        </div>
      </section>

      <section className="border-2 border-foreground bg-background">
        <div className="border-b-2 border-foreground px-5 py-4">
          <h2 className="display text-2xl sm:text-3xl">Skills</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b-2 border-foreground bg-foreground font-mono text-[10px] tracking-[0.14em] text-[#22d3e6] uppercase">
                <th className="px-4 py-3 font-medium">Skill</th>
                <th className="px-4 py-3 font-medium">Importance</th>
                <th className="px-4 py-3 font-medium">Status</th>
              </tr>
            </thead>
            <tbody>
              {gap.skills.map((skill, index) => (
                <tr
                  key={`${skill.skill}-${index}`}
                  className="border-b border-foreground/25 last:border-b-0"
                >
                  <td className="px-4 py-3 align-top">
                    <div className="text-base font-semibold">{skill.skill}</div>
                    {skill.resume_evidence && (
                      <div className="mt-1 max-w-[60ch] text-xs leading-relaxed text-muted-foreground">
                        Evidence: {skill.resume_evidence}
                      </div>
                    )}
                  </td>
                  <td className="px-4 py-3 align-top font-mono text-[11px] tracking-[0.08em] uppercase">
                    {skill.importance}
                  </td>
                  <td className="px-4 py-3 align-top">
                    <Badge variant={STATUS_VARIANT[skill.status] ?? "outline"}>
                      {skill.status}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="border-2 border-foreground bg-background p-5">
        <h2 className="display text-2xl sm:text-3xl">ATS keyword gaps</h2>
        {gap.ats_keyword_gaps.length === 0 ? (
          <p className="mt-3 font-mono text-xs tracking-[0.08em] text-muted-foreground uppercase">
            No keyword gaps found.
          </p>
        ) : (
          <div className="mt-4 flex flex-wrap gap-2">
            {gap.ats_keyword_gaps.map((keyword, index) => (
              <Badge key={`${keyword}-${index}`} variant="secondary">
                {keyword}
              </Badge>
            ))}
          </div>
        )}
      </section>

      <section className="space-y-4">
        <div className="flex items-center gap-3">
          <h2 className="display text-2xl sm:text-3xl">Bullet suggestions</h2>
          <span className="h-1 flex-1 bg-foreground" />
        </div>
        {gap.bullet_suggestions.length === 0 ? (
          <div className="border-2 border-foreground bg-background p-5">
            <p className="font-mono text-xs tracking-[0.08em] text-muted-foreground uppercase">
              No bullet suggestions.
            </p>
          </div>
        ) : (
          <ul className="space-y-4">
            {gap.bullet_suggestions.map((item, index) => (
              <li
                key={index}
                className="border-2 border-foreground bg-background p-4 sm:p-5"
              >
                <div className="grid gap-4 md:grid-cols-2">
                  <div className="space-y-1.5">
                    <p className="eyebrow text-[10px] text-muted-foreground">
                      Original
                    </p>
                    <p className="text-sm leading-relaxed sm:text-base">
                      {item.original}
                    </p>
                  </div>
                  <div className="space-y-1.5 border-2 border-foreground bg-[#ff5a1f] p-3.5">
                    <p className="eyebrow text-[10px]">Suggested</p>
                    <p className="text-sm leading-relaxed sm:text-base">
                      {item.suggested}
                    </p>
                  </div>
                </div>
                <p className="mt-4 border-t border-foreground/25 pt-3 text-sm leading-relaxed">
                  <span className="eyebrow mr-2 text-[10px]">Why</span>
                  {item.reason}
                </p>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
