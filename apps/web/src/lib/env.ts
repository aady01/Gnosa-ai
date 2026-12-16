import { z } from "zod";

const schema = z.object({
  NEXT_PUBLIC_API_URL: z.string().url().default("http://localhost:8000"),
});

const parsed = schema.parse({
  NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL || undefined,
});

export const env = {
  apiUrl: parsed.NEXT_PUBLIC_API_URL.replace(/\/+$/, ""),
};
