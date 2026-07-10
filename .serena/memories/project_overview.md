# PageSage Project Overview

## Project Purpose

Ancient Text OCR & Annotation Platform for digitizing Sanskrit, Hindi, and English multi-language books with AI-assisted layout detection and human-in-the-loop correction.

## Tech Stack

- **Frontend/Backend**: SvelteKit + TypeScript
- **Hosting**: Cloudflare Pages + GitHub Actions
- **Storage**: Cloudflare R2 (binary PDFs/images) + GitHub (metadata/annotations)
- **APIs**: Google Gemini 2.5 Flash (layout detection), GitHub API (version control), Google Drive (deprecated - see note)
- **Database**: None (file-based, git-friendly)

## Key Documents

- REQUIREMENTS.md - Complete requirements & implementation plan
- MILESTONES.md - Acceptance criteria for each milestone
- docs/use-cases.md - Detailed use cases (UC-1 through UC-15)
- docs/data-schemas.md - Data structure definitions
- CLAUDE.md - Project-specific conventions and preferences

## Development Milestones

1. **M1 (Weeks 1-2)**: Auth + Upload + View
2. **M2 (Weeks 3-4)**: PDF Processing + Quality Comparison
3. **M3 (Weeks 5-6)**: AI Integration + Annotation Editor ⚠️ **Needs splitting**

## Important Test Framework

- Vitest is the testing framework
- Must use `mcp__vitest-runner__run-vitest` (NOT npm test)
- Target 80%+ coverage, 805 existing tests
- TDD approach required
