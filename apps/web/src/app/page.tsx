import { NewAnalysisForm } from "@/components/new-analysis-form";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

export default function Home() {
  return (
    <main className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">New analysis</h1>
        <p className="text-sm text-muted-foreground">
          Upload your resume and a job description to get a grounded revision
          map.
        </p>
      </div>
      <Card>
        <CardHeader>
          <CardTitle>Resume and role</CardTitle>
          <CardDescription>
            We use the job description and recent interview reports to build
            your map.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <NewAnalysisForm />
        </CardContent>
      </Card>
    </main>
  );
}
