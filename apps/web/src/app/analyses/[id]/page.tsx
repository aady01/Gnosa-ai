import { Suspense } from "react";

import { AnalysisView } from "@/components/analysis-view";

export default function AnalysisPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  return (
    <Suspense
      fallback={
        <p className="text-sm text-muted-foreground">Loading analysis...</p>
      }
    >
      <AnalysisView params={params} />
    </Suspense>
  );
}
