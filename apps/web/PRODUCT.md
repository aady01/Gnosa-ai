# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Primary users are software and tech candidates preparing for interviews at a specific company and role. They are typically mid-career or senior engineers who have a resume ready and a job description in hand, and who want to spend their limited prep time on the topics that actually come up at that company instead of studying broadly. Secondary audiences are not confirmed.

## Product Purpose

Gnosa AI turns a resume plus a job description into a grounded interview-preparation revision map. It exists so a candidate can see which topics to study, why each one matters for this role, and what evidence supports it, instead of guessing. Success means the candidate leaves with a focused study plan they trust: they know exactly what to study next and why, with sources they can verify.

## Positioning

Every topic and practice question is grounded in recent, real interview reports with a source URL, joined to the candidate's own resume to prioritize what they still need to learn. A generic prep site or question bank cannot truthfully claim the same per-company, evidence-linked, resume-personalized map.

## Operating Context

The candidate uploads a resume (PDF or DOCX, up to 5 MB), enters the company and role title, picks or auto-detects a level band, and supplies a job description as pasted text or a URL. They then follow a progress panel through a six-stage pipeline (input parsing, gap analysis, research, topic inference, map building, verification) and review a revision map plus resume feedback. Map nodes can be checked off as studied and annotated with notes. Research is shared and cached per company, role family, and level band, so repeat requests for the same target are fast.

## Capabilities and Constraints

Confirmed functionality: resume upload and hard deletion; resume redaction before any LLM call; hybrid retrieval of interview evidence with recency filtering; per-user resume embeddings that personalize topic priority and estimated hours; SSE progress with polling fallback; a revision map with evidence counts, source links, practice questions, and curated resources; resume feedback; node completion checkboxes and timed note saving.

Constraints: the LLM never generates URLs and all displayed resources are curated or validated before display; every shown interview question traces to a record with a source URL; evidence older than the recency window is excluded while unknown dates are kept, flagged, and down-weighted; shared interview evidence is never deleted by user actions. There is currently no login (a dev user is assumed).

## Brand Commitments

The product name is Gnosa AI. No logo, palette, typography, voice guide, or other binding brand assets are established yet.

## Evidence on Hand

Interview grounding comes from real, recently scraped interview reports in the shared corpus, each carrying a source URL and metadata (company, role family, level band, round type, topics, recency). Local fixtures under `data/` and the API smoke scripts cover development and test runs. Testimonials, press, and case studies are not available and must not be fabricated.

## Product Principles

1. Ground every claim in a traceable source; never invent evidence, links, or numbers.
2. Personalize to the individual: the candidate's own resume determines priority and time estimates.
3. Prioritize what removes uncertainty: show what to study next and why, not a wall of everything.
4. Respect the candidate's prep time: cache shared research, be fast on repeats, and keep the surface scannable.
5. Protect candidate privacy: redact resume text before any model call and support hard deletion.
