"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { FileText, ShieldCheck } from "lucide-react";
import { z } from "zod";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { ApiError, createAnalysis, uploadResume } from "@/lib/api";
import type { components } from "@/lib/api-types";

const MAX_FILE_BYTES = 5 * 1024 * 1024;
const LEVELS = [
  "intern",
  "new_grad",
  "mid",
  "senior",
  "staff_plus",
] as const satisfies readonly components["schemas"]["LevelBand"][];

const LEVEL_LABELS: Record<(typeof LEVELS)[number], string> = {
  intern: "Intern",
  new_grad: "New grad",
  mid: "Mid",
  senior: "Senior",
  staff_plus: "Staff+",
};

const formSchema = z
  .object({
    file: z
      .instanceof(File, { message: "Choose a PDF or DOCX resume." })
      .refine((file) => file.size <= MAX_FILE_BYTES, {
        message: "The resume must be 5 MB or smaller.",
      })
      .refine((file) => /\.(pdf|docx)$/i.test(file.name), {
        message: "Only PDF and DOCX resumes are supported.",
      }),
    company: z
      .string()
      .trim()
      .min(1, "Company is required.")
      .max(100, "Company must be 100 characters or fewer."),
    role_title: z
      .string()
      .trim()
      .min(1, "Role title is required.")
      .max(150, "Role title must be 150 characters or fewer."),
    level_band: z.enum(["auto", ...LEVELS]),
    mode: z.enum(["text", "url"]),
    jd_text: z.string(),
    jd_url: z.string(),
  })
  .superRefine((value, ctx) => {
    if (value.mode === "text") {
      if (value.jd_text.length < 200 || value.jd_text.length > 20000) {
        ctx.addIssue({
          code: "custom",
          path: ["jd_text"],
          message: "Job description must be between 200 and 20000 characters.",
        });
      }
    } else {
      const parsed = z.string().url().safeParse(value.jd_url);
      if (!parsed.success) {
        ctx.addIssue({
          code: "custom",
          path: ["jd_url"],
          message: "Enter a valid job description URL.",
        });
      }
    }
  });

type FormValues = z.infer<typeof formSchema>;

function FieldError({ id, children }: { id: string; children?: string }) {
  if (!children) return null;
  return (
    <p id={id} className="field-error">
      {children}
    </p>
  );
}

export function NewAnalysisForm() {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [company, setCompany] = useState("");
  const [roleTitle, setRoleTitle] = useState("");
  const [level, setLevel] = useState("auto");
  const [mode, setMode] = useState<"text" | "url">("text");
  const [jdText, setJdText] = useState("");
  const [jdUrl, setJdUrl] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [apiError, setApiError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setApiError(null);
    const candidate: FormValues = {
      file: file as File,
      company,
      role_title: roleTitle,
      level_band: level as FormValues["level_band"],
      mode,
      jd_text: jdText,
      jd_url: jdUrl,
    };
    const parsed = formSchema.safeParse(candidate);
    if (!parsed.success) {
      const next: Record<string, string> = {};
      for (const issue of parsed.error.issues) {
        const key = String(issue.path[0] ?? "form");
        next[key] ??= issue.message;
      }
      setErrors(next);
      return;
    }
    setErrors({});
    setSubmitting(true);
    try {
      const values = parsed.data;
      const resume = await uploadResume(values.file);
      const analysis = await createAnalysis({
        resume_id: resume.id,
        company: values.company,
        role_title: values.role_title,
        jd_text: values.mode === "text" ? values.jd_text : undefined,
        jd_url: values.mode === "url" ? values.jd_url : undefined,
        level_band:
          values.level_band === "auto"
            ? undefined
            : (values.level_band as components["schemas"]["LevelBand"]),
        force_refresh: false,
      });
      router.push(`/analyses/${analysis.id}`);
    } catch (error) {
      setApiError(
        error instanceof ApiError ? error.message : "Something went wrong.",
      );
      setSubmitting(false);
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="grid lg:grid-cols-[minmax(0,1fr)_minmax(0,1.08fr)]"
      noValidate
    >
      <div className="space-y-7 border-b-2 border-foreground p-5 sm:p-7 lg:border-r-2 lg:border-b-0">
        <div className="flex flex-wrap items-baseline justify-between gap-2 border-b-2 border-foreground pb-3">
          <h3 className="display text-2xl">01 / Resume + target</h3>
          <span className="eyebrow text-[10px] text-muted-foreground">
            Required
          </span>
        </div>

        <div className="space-y-2.5">
          <Label htmlFor="resume">Resume (PDF or DOCX, max 5 MB)</Label>
          <Input
            id="resume"
            type="file"
            accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            onChange={(event) => setFile(event.target.files?.[0] ?? null)}
            aria-invalid={Boolean(errors.file)}
            aria-describedby={errors.file ? "resume-error" : undefined}
            className="h-auto py-3"
          />
          {file && (
            <p className="flex items-center gap-2 font-mono text-[11px] tracking-[0.04em] text-muted-foreground uppercase">
              <FileText className="size-3.5 shrink-0" />
              <span className="truncate">{file.name}</span>
              <span className="shrink-0">
                · {Math.max(1, Math.ceil(file.size / 1024))} KB
              </span>
            </p>
          )}
          <FieldError id="resume-error">{errors.file}</FieldError>
        </div>

        <div className="grid gap-5 sm:grid-cols-2">
          <div className="space-y-2.5">
            <Label htmlFor="company">Company</Label>
            <Input
              id="company"
              value={company}
              maxLength={100}
              placeholder="Acme Robotics"
              onChange={(event) => setCompany(event.target.value)}
              aria-invalid={Boolean(errors.company)}
              aria-describedby={errors.company ? "company-error" : undefined}
            />
            <FieldError id="company-error">{errors.company}</FieldError>
          </div>
          <div className="space-y-2.5">
            <Label htmlFor="role">Role title</Label>
            <Input
              id="role"
              value={roleTitle}
              maxLength={150}
              placeholder="Senior Backend Engineer"
              onChange={(event) => setRoleTitle(event.target.value)}
              aria-invalid={Boolean(errors.role_title)}
              aria-describedby={errors.role_title ? "role-error" : undefined}
            />
            <FieldError id="role-error">{errors.role_title}</FieldError>
          </div>
        </div>

        <div className="space-y-2.5">
          <Label htmlFor="level">Level</Label>
          <Select
            value={level}
            onValueChange={(value) =>
              setLevel(typeof value === "string" ? value : "")
            }
          >
            <SelectTrigger id="level" className="w-full sm:w-64">
              <SelectValue>
                {(value: unknown) =>
                  typeof value === "string" && value !== "auto"
                    ? (LEVEL_LABELS[value as (typeof LEVELS)[number]] ?? value)
                    : "Auto-detect"
                }
              </SelectValue>
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="auto">Auto-detect</SelectItem>
              {LEVELS.map((item) => (
                <SelectItem key={item} value={item}>
                  {LEVEL_LABELS[item]}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <p className="text-xs leading-relaxed text-muted-foreground">
            Filters which interview reports are searched. Auto-detect reads the
            level from your resume and the job description.
          </p>
        </div>
      </div>

      <div className="flex flex-col gap-6 p-5 sm:p-7">
        <div className="flex flex-wrap items-baseline justify-between gap-2 border-b-2 border-foreground pb-3">
          <h3 className="display text-2xl">02 / Job description</h3>
          <span className="eyebrow text-[10px] text-muted-foreground">
            Paste text or URL
          </span>
        </div>

        <fieldset className="space-y-4">
          <legend className="sr-only">Job description</legend>
          <div className="inline-flex border-2 border-foreground bg-[#eafcff] p-0.5">
            <Button
              type="button"
              size="sm"
              variant={mode === "text" ? "default" : "ghost"}
              onClick={() => setMode("text")}
              aria-pressed={mode === "text"}
              className="shadow-none active:translate-x-0 active:translate-y-0"
            >
              Paste text
            </Button>
            <Button
              type="button"
              size="sm"
              variant={mode === "url" ? "default" : "ghost"}
              onClick={() => setMode("url")}
              aria-pressed={mode === "url"}
              className="shadow-none active:translate-x-0 active:translate-y-0"
            >
              Use URL
            </Button>
          </div>

          {mode === "text" ? (
            <div className="space-y-2.5">
              <Label htmlFor="jd_text">Job description text</Label>
              <Textarea
                id="jd_text"
                rows={10}
                value={jdText}
                placeholder="Paste the full job description here..."
                onChange={(event) => setJdText(event.target.value)}
                aria-invalid={Boolean(errors.jd_text)}
                aria-describedby={
                  errors.jd_text ? "jd-text-error" : "jd-text-count"
                }
              />
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p
                  id="jd-text-count"
                  className="font-mono text-[11px] tabular-nums text-muted-foreground"
                >
                  {jdText.length} / 20000 characters · minimum 200
                </p>
                <span
                  aria-hidden="true"
                  className={`h-2 w-2 border-2 border-foreground ${
                    jdText.length >= 200 ? "bg-[#ff5a1f]" : "bg-transparent"
                  }`}
                />
              </div>
              <FieldError id="jd-text-error">{errors.jd_text}</FieldError>
            </div>
          ) : (
            <div className="space-y-2.5">
              <Label htmlFor="jd_url">Job description URL</Label>
              <Input
                id="jd_url"
                type="url"
                value={jdUrl}
                placeholder="https://..."
                onChange={(event) => setJdUrl(event.target.value)}
                aria-invalid={Boolean(errors.jd_url)}
                aria-describedby={errors.jd_url ? "jd-url-error" : undefined}
              />
              <FieldError id="jd-url-error">{errors.jd_url}</FieldError>
            </div>
          )}
        </fieldset>

        <div className="mt-auto space-y-4">
          {apiError && (
            <p
              role="alert"
              className="border-2 border-foreground bg-[#ff5a1f] p-3 font-mono text-xs font-medium text-foreground"
            >
              {apiError}
            </p>
          )}

          <Button
            type="submit"
            size="lg"
            disabled={submitting}
            className="h-14 w-full justify-between px-5 text-xs shadow-[5px_5px_0_#ff5a1f]"
          >
            <span>{submitting ? "Building your map..." : "Build my map"}</span>
            <span aria-hidden="true" className="text-base">
              -&gt;
            </span>
          </Button>

          <p className="flex items-start gap-2 font-mono text-[10px] leading-relaxed tracking-[0.05em] text-muted-foreground uppercase">
            <ShieldCheck className="mt-0.5 size-3.5 shrink-0" />
            We use the job description and recent interview reports to build
            your map. Resume text is redacted before any model call.
          </p>
        </div>
      </div>
    </form>
  );
}
