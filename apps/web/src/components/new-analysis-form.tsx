"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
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
    <form onSubmit={handleSubmit} className="space-y-5" noValidate>
      <div className="space-y-2">
        <Label htmlFor="resume">Resume (PDF or DOCX, max 5 MB)</Label>
        <Input
          id="resume"
          type="file"
          accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
          onChange={(event) => setFile(event.target.files?.[0] ?? null)}
          aria-invalid={Boolean(errors.file)}
        />
        {errors.file && (
          <p className="text-sm text-destructive">{errors.file}</p>
        )}
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-2">
          <Label htmlFor="company">Company</Label>
          <Input
            id="company"
            value={company}
            maxLength={100}
            onChange={(event) => setCompany(event.target.value)}
            aria-invalid={Boolean(errors.company)}
          />
          {errors.company && (
            <p className="text-sm text-destructive">{errors.company}</p>
          )}
        </div>
        <div className="space-y-2">
          <Label htmlFor="role">Role title</Label>
          <Input
            id="role"
            value={roleTitle}
            maxLength={150}
            onChange={(event) => setRoleTitle(event.target.value)}
            aria-invalid={Boolean(errors.role_title)}
          />
          {errors.role_title && (
            <p className="text-sm text-destructive">{errors.role_title}</p>
          )}
        </div>
      </div>

      <div className="space-y-2">
        <Label htmlFor="level">Level</Label>
        <Select
          value={level}
          onValueChange={(value) =>
            setLevel(typeof value === "string" ? value : "")
          }
        >
          <SelectTrigger id="level" className="w-full sm:w-60">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="auto">Auto-detect</SelectItem>
            {LEVELS.map((item) => (
              <SelectItem key={item} value={item}>
                {item}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <fieldset className="space-y-3">
        <legend className="text-sm font-medium">Job description</legend>
        <div className="flex gap-2">
          <Button
            type="button"
            variant={mode === "text" ? "default" : "outline"}
            onClick={() => setMode("text")}
            aria-pressed={mode === "text"}
          >
            Paste text
          </Button>
          <Button
            type="button"
            variant={mode === "url" ? "default" : "outline"}
            onClick={() => setMode("url")}
            aria-pressed={mode === "url"}
          >
            Use URL
          </Button>
        </div>
        {mode === "text" ? (
          <div className="space-y-2">
            <Label htmlFor="jd_text">Job description text</Label>
            <Textarea
              id="jd_text"
              rows={8}
              value={jdText}
              onChange={(event) => setJdText(event.target.value)}
              aria-invalid={Boolean(errors.jd_text)}
            />
            <p className="text-xs text-muted-foreground">
              {jdText.length} / 20000 characters (minimum 200)
            </p>
            {errors.jd_text && (
              <p className="text-sm text-destructive">{errors.jd_text}</p>
            )}
          </div>
        ) : (
          <div className="space-y-2">
            <Label htmlFor="jd_url">Job description URL</Label>
            <Input
              id="jd_url"
              type="url"
              value={jdUrl}
              onChange={(event) => setJdUrl(event.target.value)}
              aria-invalid={Boolean(errors.jd_url)}
            />
            {errors.jd_url && (
              <p className="text-sm text-destructive">{errors.jd_url}</p>
            )}
          </div>
        )}
      </fieldset>

      {apiError && (
        <p role="alert" className="text-sm text-destructive">
          {apiError}
        </p>
      )}

      <Button type="submit" disabled={submitting}>
        {submitting ? "Building your map..." : "Build my map"}
      </Button>
    </form>
  );
}
