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
        <main className="mx-auto max-w-[1200px] px-4 py-10 sm:px-6">
          <div className="hard-shadow border-2 border-foreground bg-background p-6 sm:p-10">
            <p className="eyebrow text-[10px]">Loading</p>
            <p className="display mt-2 text-4xl sm:text-6xl">
              Loading analysis...
            </p>
            <div className="progress-stripes mt-6 h-4 w-full border-2 border-foreground" />
          </div>
        </main>
      }
    >
      <AnalysisView params={params} />
    </Suspense>
  );
}
