"use client";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { GapAnalysis } from "@/lib/api";

const FIT_VARIANT: Record<string, "default" | "secondary" | "destructive"> = {
  strong: "default",
  moderate: "secondary",
  weak: "destructive",
};

const STATUS_VARIANT: Record<string, "default" | "secondary" | "destructive"> =
  {
    matched: "default",
    weak: "secondary",
    missing: "destructive",
  };

export function ResumeFeedback({ gap }: { gap: GapAnalysis }) {
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant={FIT_VARIANT[gap.overall_fit] ?? "secondary"}>
          Fit: {gap.overall_fit}
        </Badge>
        <p className="text-sm">{gap.summary}</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Skills</CardTitle>
        </CardHeader>
        <CardContent>
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b">
                <th className="py-2 pr-3 font-medium">Skill</th>
                <th className="py-2 pr-3 font-medium">Importance</th>
                <th className="py-2 font-medium">Status</th>
              </tr>
            </thead>
            <tbody>
              {gap.skills.map((skill, index) => (
                <tr
                  key={`${skill.skill}-${index}`}
                  className="border-b last:border-0"
                >
                  <td className="py-2 pr-3 align-top">
                    <div>{skill.skill}</div>
                    {skill.resume_evidence && (
                      <div className="text-xs text-muted-foreground">
                        Evidence: {skill.resume_evidence}
                      </div>
                    )}
                  </td>
                  <td className="py-2 pr-3 align-top">{skill.importance}</td>
                  <td className="py-2 align-top">
                    <Badge
                      variant={STATUS_VARIANT[skill.status] ?? "secondary"}
                    >
                      {skill.status}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>ATS keyword gaps</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-2">
          {gap.ats_keyword_gaps.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No keyword gaps found.
            </p>
          ) : (
            gap.ats_keyword_gaps.map((keyword, index) => (
              <Badge key={`${keyword}-${index}`} variant="outline">
                {keyword}
              </Badge>
            ))
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Bullet suggestions</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {gap.bullet_suggestions.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No bullet suggestions.
            </p>
          ) : (
            gap.bullet_suggestions.map((item, index) => (
              <div
                key={index}
                className="space-y-1 border-b pb-3 last:border-0 last:pb-0"
              >
                <p className="text-sm">
                  <span className="font-medium">Original:</span> {item.original}
                </p>
                <p className="text-sm">
                  <span className="font-medium">Suggested:</span>{" "}
                  {item.suggested}
                </p>
                <p className="text-sm text-muted-foreground">
                  <span className="font-medium">Why:</span> {item.reason}
                </p>
              </div>
            ))
          )}
        </CardContent>
      </Card>
    </div>
  );
}
