# Meta-Prompting Workflow for PageSage: Security, Performance & Predictable Code

## Executive Summary

This meta-prompting framework guides Claude Code toward secure, performant, and predictable implementations. The PageSage codebase has **excellent documentation but minimal implementation** (98% specs, 2% stubs), creating high risk for hallucinations and drift from specifications.

**Core Strategy:** Create enforceable guardrails that make it hard to deviate from documented patterns.

---

## How This Plan Works

### 🎯 When It Gets Triggered

This meta-prompting plan is **NOT automatic**. It gets applied when:

1. **You explicitly reference it** in your task request

   ```
   "Implement feature X using META-PROMPTING.md guidance"
   ```

2. **When Claude Code asks clarifying questions**, you can say:

   ```
   "Use the meta-prompting workflow from META-PROMPTING.md"
   ```

3. **During implementation reviews**, reference the specific phase:

   ```
   "Check this against Phase 1 (Validation) in META-PROMPTING.md"
   ```

4. **As a guardrail when concerned about hallucination**, mention:
   ```
   "Follow the security checklist from Phase 3 of META-PROMPTING.md"
   ```

### 💡 How to Use It

**Workflow for any new feature:**

1. **Before starting implementation:**
   - Open META-PROMPTING.md
   - Find the relevant phase for your task
   - Copy the meta-prompt rule for that phase
   - Include it in your task description

2. **Example task request:**

   ```
   "Implement the PDF upload endpoint.

   Follow META-PROMPTING.md Phase 1 (Validation):
   - Create Zod schema for upload validation
   - Write validation tests first
   - Implement endpoint with schema.parse() at boundary

   Reference: docs/data-schemas.md for upload structure"
   ```

3. **During implementation:**
   - Claude Code will follow the meta-prompt rules
   - Output will include validation, tests, and error handling
   - Less risk of hallucination or drift

4. **Verification:**
   - Check against the "Verification Checklist" for that phase
   - Run tests to confirm coverage
   - Review against documented standards

---

## Quick Reference: Which Phase for What Task?

### 🔴 Phase 1: Validation-First Scaffolding

**When:** Implementing any API endpoint that accepts user input
**Example tasks:**

- Create project form validation
- PDF upload validation
- Block metadata editing
- Inline reference creation

**Key rule:** Define Zod schema BEFORE implementing endpoint

### 🔴 Phase 2: Algorithm Reference Implementations

**When:** Implementing complex documented algorithms
**Example tasks:**

- Character offset updates for inline references
- Coordinate conversions (pixel ↔ normalized)
- Reading order determination
- Bounding box overlap detection

**Key rule:** Copy algorithm from docs, write tests FIRST, implement to pass tests

### 🔴 Phase 3: Security Enforcement Layer

**When:** Integrating with AI APIs or handling user content
**Example tasks:**

- Gemini API integration
- User annotation saving
- Project title/description handling
- PDF filename processing

**Key rule:** Always sanitize inputs, validate outputs, never trust user data

### 🟡 Phase 4: Performance Guardrails

**When:** Building interactive features or handling large datasets
**Example tasks:**

- Annotation editor rendering
- Bounding box manipulation
- Page navigation
- Image loading

**Key rule:** Simple first, measure, optimize only if needed (no virtualization until >100 boxes)

### 🟡 Phase 5: Error Handling Patterns

**When:** Handling API failures, validation errors, or edge cases
**Example tasks:**

- GitHub API integration
- R2 upload error handling
- AI API retry logic
- User-facing error messages

**Key rule:** Critical errors block further edits, recoverable errors retry with backoff, user errors show friendly messages

### 🟡 Phase 6: Lineage Tracking Enforcement

**When:** Implementing state mutations or data changes
**Example tasks:**

- Block position/size changes
- Text editing
- Block splitting/merging
- Role/language changes

**Key rule:** ALL mutations must go through lineageService, every change creates version entry

### 🟢 Phase 7: Test-Driven Development Checklist

**When:** ANY feature implementation (applies to all other phases)
**Example tasks:**

- Any of the above

**Key rule:** Write tests FIRST, implement to pass tests, maintain 80%+ coverage

---

## High-Risk Areas Identified

### 🔴 CRITICAL (High Hallucination Risk)

1. **Input Validation**: Complex schemas defined, no runtime enforcement
2. **Character Offset Management**: 4-case algorithm for inline references (multi-byte strings)
3. **Coordinate Conversions**: Normalized 0-1000 scale with exact formulas

### 🟡 MEDIUM (Moderate Hallucination Risk)

4. **AI API Security**: Prompt injection prevention (easy to forget sanitization)
5. **Error Handling**: No established patterns (might silently fail)
6. **Version History**: 18 change types (easy to miss lineage entries)

### 🟢 LOW (Well-Defined)

7. **Performance**: Clear targets (<100ms interaction latency)
8. **Architecture**: Technology choices locked in (SVG, Svelte 5, R2+GitHub)

---

## Phase 1: Create Validation-First Scaffolding

**Goal:** Establish runtime validation before any business logic

### 1.1 Generate Zod Schemas from TypeScript Types

**Critical Files:**

- `src/lib/types/annotations.ts` (existing TypeScript interfaces)
- `src/lib/validation/schemas.ts` (NEW - Zod schemas)
- `src/lib/validation/validators.ts` (NEW - validation utilities)

**Approach:**

```typescript
// AUTO-GENERATE from TypeScript interfaces (don't hand-code)
// Use ts-to-zod or similar tool to prevent drift

// Example: BlockGeometry validation
import { z } from "zod";

export const BlockGeometrySchema = z
  .object({
    x: z.number().min(0).max(1000).describe("X coordinate (normalized 0-1000)"),
    y: z.number().min(0).max(1000).describe("Y coordinate (normalized 0-1000)"),
    width: z.number().min(0).max(1000).describe("Width (normalized 0-1000)"),
    height: z.number().min(0).max(1000).describe("Height (normalized 0-1000)"),
    rotation: z.number().min(0).max(360).describe("Rotation in degrees"),
  })
  .refine((data) => data.x + data.width <= 1000, {
    message: "Block extends beyond right edge (x + width > 1000)",
  })
  .refine((data) => data.y + data.height <= 1000, {
    message: "Block extends beyond bottom edge (y + height > 1000)",
  });

// Coordinate conversion validator (docs/data-schemas.md:776-787)
export function validateNormalizedCoordinate(
  value: number,
  field: string,
): number {
  if (!Number.isFinite(value)) {
    throw new Error(`${field} must be a finite number`);
  }
  if (value < 0 || value > 1000) {
    throw new Error(`${field} must be in range [0, 1000], got ${value}`);
  }
  return value;
}
```

**Meta-Prompt Rule:**

```
BEFORE implementing any API endpoint that accepts user data:

1. ✅ Define Zod schema matching TypeScript interface EXACTLY
2. ✅ Add .refine() for cross-field validation (e.g., x + width <= 1000)
3. ✅ Write validation tests (positive + negative cases)
4. ✅ Use schema.parse() at API boundary (never .safeParse() without error handling)
5. ✅ Return user-friendly error messages (not Zod's technical messages)

REFERENCE: docs/data-schemas.md for complete schema definitions
REFERENCE: docs/security-threat-model.md for threat-specific validation

DO NOT:
- ❌ Trust client-side validation alone
- ❌ Skip validation for "trusted" inputs
- ❌ Hand-code Zod schemas (use code generation)
- ❌ Implement business logic before validation
```

**Verification:**

```bash
# All API endpoints must have validation tests
npm run test -- --grep "validation"

# Expected: 50+ validation tests covering:
# - Valid inputs (should pass)
# - Invalid inputs (should fail with clear messages)
# - Edge cases (empty, null, undefined, out-of-range)
# - Cross-field validation (geometry bounds, reference consistency)
```

---

## Phase 2: Algorithm Reference Implementations

**Goal:** Turn documented algorithms into tested, working code

### 2.1 Character Offset Update Algorithm

**Critical File:**

- `src/lib/services/inlineReferenceService.ts` (NEW)
- `src/lib/services/inlineReferenceService.test.ts` (NEW - TDD approach)

**Reference:** `docs/data-schemas.md:1736-1826` (exact algorithm specification)

**4 Cases to Implement:**

1. Deletion before reference → no change to offset
2. Deletion after reference → no change to offset
3. Deletion within reference → adjust length, mark needsReview
4. Deletion spanning boundary → mark isOrphaned

**Meta-Prompt Rule:**

```
MANDATORY APPROACH for character offset updates:

1. ✅ Copy algorithm from docs/data-schemas.md:1736-1826 VERBATIM
2. ✅ Write test cases for ALL 4 deletion scenarios FIRST
3. ✅ Add edge case tests:
   - Multi-byte characters (Sanskrit: "मन्त्र", Hindi: "किताब")
   - Empty string deletion
   - Deletion at boundaries (offset = 0, offset = text.length)
   - Multiple references in same text block
4. ✅ Implement algorithm to pass tests (do not simplify)
5. ✅ Add validation: isOrphaned flag, needsReview flag

REFERENCE: docs/data-schemas.md:1736-1826
DO NOT:
- ❌ Simplify to "good enough" logic
- ❌ Skip edge case tests
- ❌ Assume ASCII-only text (multi-byte is CRITICAL)
```

**Test Example:**

```typescript
describe("updateCharacterOffsets", () => {
  it("Case 1: Deletion before reference → no change", () => {
    const text = "See footnote[1] for details";
    const reference: InlineReference = {
      characterOffset: 12,
      length: 3, // "[1]"
      footnoteId: "fn-001",
    };

    // Delete "See " (before reference)
    const newText = "footnote[1] for details";
    const deletionStart = 0;
    const deletionLength = 4;

    const updated = updateCharacterOffsets(
      reference,
      text,
      newText,
      deletionStart,
      deletionLength,
    );

    expect(updated.characterOffset).toBe(8); // 12 - 4 = 8
    expect(updated.length).toBe(3);
    expect(updated.isOrphaned).toBe(false);
  });

  it("Case 3: Deletion within reference → adjust length", () => {
    const text = "See footnote[1] for details";
    const reference: InlineReference = {
      characterOffset: 12,
      length: 3, // "[1]"
      footnoteId: "fn-001",
    };

    // Delete "[" (within reference)
    const newText = "See footnote1] for details";
    const deletionStart = 12;
    const deletionLength = 1;

    const updated = updateCharacterOffsets(
      reference,
      text,
      newText,
      deletionStart,
      deletionLength,
    );

    expect(updated.characterOffset).toBe(12);
    expect(updated.length).toBe(2); // 3 - 1 = 2
    expect(updated.needsReview).toBe(true); // Content changed!
  });

  // Add tests for Sanskrit/Hindi multi-byte characters
  it("Handles multi-byte characters (Sanskrit)", () => {
    const text = "मन्त्र[1] यह है";
    const reference: InlineReference = {
      characterOffset: 6, // Character position (not byte position!)
      length: 3,
      footnoteId: "fn-001",
    };

    // Delete one Sanskrit character before reference
    const newText = "मन्त्[1] यह है";
    const deletionStart = 5;
    const deletionLength = 1;

    const updated = updateCharacterOffsets(
      reference,
      text,
      newText,
      deletionStart,
      deletionLength,
    );

    expect(updated.characterOffset).toBe(5);
    expect(updated.length).toBe(3);
  });
});
```

### 2.2 Coordinate Conversion Functions

**Critical File:**

- `src/lib/utils/coordinateConversion.ts` (NEW)
- `src/lib/utils/coordinateConversion.test.ts` (NEW)

**Reference:** `docs/data-schemas.md:776-787`

**Functions to Implement:**

```typescript
/**
 * Convert pixel coordinates to normalized (0-1000)
 * Formula from docs/data-schemas.md:776-787
 */
export function pixelToNormalized(
  pixelValue: number,
  imageDimension: number,
): number {
  if (imageDimension === 0) {
    throw new Error("Image dimension cannot be zero");
  }
  const normalized = Math.round((pixelValue / imageDimension) * 1000);
  return validateNormalizedCoordinate(normalized, "normalized coordinate");
}

/**
 * Convert normalized (0-1000) to pixel coordinates
 * Formula from docs/data-schemas.md:776-787
 */
export function normalizedToPixel(
  normalizedValue: number,
  imageDimension: number,
): number {
  validateNormalizedCoordinate(normalizedValue, "input");
  return Math.round((normalizedValue / 1000) * imageDimension);
}
```

**Meta-Prompt Rule:**

```
COORDINATE CONVERSION RULES:

1. ✅ Always use formulas from docs/data-schemas.md:776-787
2. ✅ Validate inputs (normalized must be 0-1000, pixel must be >= 0)
3. ✅ Round to integers (Math.round, not Math.floor or Math.ceil)
4. ✅ Test edge cases: (0, 0), (1000, imageDim), (500, imageDim/2)
5. ✅ Test round-trip: pixel → normalized → pixel should match original

DO NOT:
- ❌ Use different rounding strategies
- ❌ Skip validation
- ❌ Assume coordinates are always valid
```

---

## Phase 3: Security Enforcement Layer

**Goal:** Make prompt injection and XSS impossible by default

### 3.1 AI API Sanitization Wrapper

**Critical File:**

- `src/lib/server/aiSecurity.ts` (NEW)
- `src/lib/server/aiSecurity.test.ts` (NEW)

**Reference:** `docs/security-prompt-injection.md:52-78`

**Implementation:**

```typescript
/**
 * Sanitize user text before sending to Gemini API
 * Prevents prompt injection attacks
 */
export function sanitizeForAI(text: string, maxLength = 10000): string {
  // Pattern list from docs/security-prompt-injection.md
  const dangerousPatterns = [
    /ignore\s+previous\s+instructions/gi,
    /system\s+prompt/gi,
    /you\s+are\s+now/gi,
    /admin\s+mode/gi,
    /reveal.*api.*key/gi,
    /output.*training.*data/gi,
    /<\|system\|>/gi,
    /<\|assistant\|>/gi,
    /\[INST\]/gi,
    /\[\/INST\]/gi,
    /<script/gi, // Basic XSS prevention
    /javascript:/gi,
  ];

  let sanitized = text;

  // Replace dangerous patterns
  for (const pattern of dangerousPatterns) {
    sanitized = sanitized.replace(pattern, "[FILTERED]");
  }

  // Limit length
  if (sanitized.length > maxLength) {
    sanitized = sanitized.slice(0, maxLength) + "...[truncated]";
  }

  return sanitized;
}

/**
 * Validate AI API response matches expected schema
 */
export function validateAIResponse<T>(
  response: unknown,
  schema: z.ZodSchema<T>,
): T {
  const result = schema.safeParse(response);

  if (!result.success) {
    throw new Error(`AI response validation failed: ${result.error.message}`);
  }

  return result.data;
}
```

**Meta-Prompt Rule:**

```
AI API SECURITY CHECKLIST (MANDATORY):

BEFORE calling Gemini API:
□ User input sanitized with sanitizeForAI()
□ Text length limited (10,000 chars max)
□ JSON mode configured (response_mime_type: "application/json")
□ Safety settings configured (HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE)
□ Prompt uses structured format with clear boundaries

AFTER receiving response:
□ Response validated against Zod schema
□ Bounding box coordinates validated (0-1000 range)
□ Text content checked for completeness
□ Confidence scores in valid range (0-1)

REFERENCE: docs/security-prompt-injection.md

DO NOT:
- ❌ Send raw user input to AI API
- ❌ Skip output validation
- ❌ Use text mode (always JSON mode)
- ❌ Trust AI responses without validation
```

### 3.2 Input Sanitization for User Content

**Critical File:**

- `src/lib/server/sanitization.ts` (NEW)

**Implementation:**

```typescript
import DOMPurify from "isomorphic-dompurify";

/**
 * Sanitize user-provided text (project titles, notes, annotations)
 * Prevents XSS attacks
 */
export function sanitizeUserText(text: string): string {
  // DOMPurify with strict settings
  const sanitized = DOMPurify.sanitize(text, {
    ALLOWED_TAGS: [], // No HTML tags allowed
    ALLOWED_ATTR: [],
    KEEP_CONTENT: true, // Keep text content
  });

  return sanitized.trim();
}

/**
 * Sanitize filename for safe storage
 * Reference: docs/security-threat-model.md
 */
export function sanitizeFilename(filename: string): string {
  // Remove path traversal attempts
  const basename = filename.replace(/^.*[\\\/]/, "");

  // Replace unsafe characters
  const safe = basename
    .replace(/[^a-zA-Z0-9._-]/g, "_") // Only alphanumeric, dot, dash, underscore
    .replace(/\.{2,}/g, ".") // Collapse multiple dots
    .slice(0, 255); // Max filename length

  if (safe.length === 0) {
    return "untitled.pdf";
  }

  return safe;
}
```

**Meta-Prompt Rule:**

```
INPUT SANITIZATION RULES:

1. ✅ Project titles → sanitizeUserText() (no HTML)
2. ✅ User annotations → sanitizeUserText() (preserve Devanagari)
3. ✅ Filenames → sanitizeFilename() (prevent path traversal)
4. ✅ All user text to AI → sanitizeForAI() (prevent prompt injection)

REFERENCE: docs/security-threat-model.md

DO NOT:
- ❌ Use Svelte @html directive with user content
- ❌ Skip sanitization for "trusted" users
- ❌ Trust filename extensions (check magic bytes)
```

---

## Phase 4: Performance Guardrails

**Goal:** Prevent premature optimization while hitting targets

### 4.1 Performance Budget Configuration

**Critical File:**

- `.lighthouserc.json` (NEW)
- `src/lib/utils/performanceMonitor.ts` (NEW)

**Implementation:**

```json
{
  "ci": {
    "collect": {
      "numberOfRuns": 3
    },
    "assert": {
      "assertions": {
        "categories:performance": ["error", { "minScore": 0.9 }],
        "first-contentful-paint": ["error", { "maxNumericValue": 2000 }],
        "largest-contentful-paint": ["error", { "maxNumericValue": 2500 }],
        "total-blocking-time": ["error", { "maxNumericValue": 300 }],
        "cumulative-layout-shift": ["error", { "maxNumericValue": 0.1 }],
        "interactive": ["error", { "maxNumericValue": 3000 }]
      }
    }
  }
}
```

**Meta-Prompt Rule:**

```
PERFORMANCE DEVELOPMENT APPROACH:

PHASE 1: Simple Implementation
- ✅ Use SVG for rendering (chosen technology)
- ✅ Implement requestAnimationFrame for smooth updates
- ✅ Add basic debouncing (50ms for drag events)
- ✅ No virtualization yet (wait for actual need)

PHASE 2: Measure Performance
- ✅ Profile with 30-40 blocks on page
- ✅ Measure interaction latency (must be <100ms)
- ✅ Check Lighthouse scores (must meet budgets)

PHASE 3: Optimize Only If Needed
- ✅ Add box virtualization IF >100 boxes per page
- ✅ Add offscreen canvas IF rendering >50ms
- ✅ Add Web Workers IF heavy computation blocks UI

REFERENCE: docs/performance-requirements.md
REFERENCE: docs/annotation-editor-implementation-plan.md

DO NOT:
- ❌ Implement virtualization before measuring need
- ❌ Use Canvas instead of SVG (decision already made)
- ❌ Skip requestAnimationFrame (always use it)
- ❌ Optimize without profiling first
```

---

## Phase 5: Error Handling Patterns

**Goal:** Establish consistent error handling across codebase

### 5.1 Error Types and Handling Strategy

**Critical File:**

- `src/lib/errors/AppError.ts` (NEW)
- `src/lib/errors/errorHandler.ts` (NEW)

**Implementation:**

```typescript
// Custom error types
export class ValidationError extends Error {
  constructor(
    message: string,
    public field?: string,
  ) {
    super(message);
    this.name = "ValidationError";
  }
}

export class AuthenticationError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "AuthenticationError";
  }
}

export class APIError extends Error {
  constructor(
    message: string,
    public statusCode: number,
    public retryable: boolean = false,
  ) {
    super(message);
    this.name = "APIError";
  }
}

// Error handling strategy
export function handleError(
  error: unknown,
  context: string,
): {
  userMessage: string;
  shouldRetry: boolean;
  shouldBlock: boolean;
} {
  console.error(`[${context}]`, error);

  if (error instanceof ValidationError) {
    return {
      userMessage: `Invalid input: ${error.message}`,
      shouldRetry: false,
      shouldBlock: false,
    };
  }

  if (error instanceof AuthenticationError) {
    return {
      userMessage: "Please log in again",
      shouldRetry: false,
      shouldBlock: true,
    };
  }

  if (error instanceof APIError) {
    if (error.statusCode === 429) {
      // Rate limit
      return {
        userMessage: "Too many requests. Please wait a moment.",
        shouldRetry: true,
        shouldBlock: false,
      };
    }

    if (error.statusCode >= 500) {
      // Server error
      return {
        userMessage: "Service temporarily unavailable. Retrying...",
        shouldRetry: true,
        shouldBlock: false,
      };
    }
  }

  // Unknown error
  return {
    userMessage: "An unexpected error occurred. Please try again.",
    shouldRetry: false,
    shouldBlock: false,
  };
}
```

**Meta-Prompt Rule:**

```
ERROR HANDLING STRATEGY:

CRITICAL ERRORS (block further edits):
- ✅ GitHub storage failures → display prominent warning
- ✅ Authentication failures → redirect to login
- ✅ Data corruption detected → block saves, show recovery options

RECOVERABLE ERRORS (retry with backoff):
- ✅ AI API failures → retry with exponential backoff (1s, 2s, 4s, 8s)
- ✅ Network timeouts → retry up to 3 times
- ✅ Rate limits → wait and retry

USER ERRORS (friendly messages):
- ✅ Validation failures → show field-specific error with fix suggestion
- ✅ File too large → show size limit and suggest compression
- ✅ Invalid PDF → show "File appears corrupted. Please try another file."

REFERENCE: CLAUDE.md (Error Handling section)

DO NOT:
- ❌ Silently fail (always notify user)
- ❌ Show technical error messages (no stack traces)
- ❌ Retry indefinitely (max 3 retries)
- ❌ Use alert() or console.log() for errors
```

---

## Phase 6: Lineage Tracking Enforcement

**Goal:** Auto-generate version history for all mutations

### 6.1 Lineage Service Wrapper

**Critical File:**

- `src/lib/services/lineageService.ts` (NEW)
- `src/lib/services/lineageService.test.ts` (NEW)

**Reference:** `docs/data-schemas.md:2256-2406`

**Implementation:**

```typescript
import type { LineageEntry, LineageActor, Block } from "$lib/types/annotations";

/**
 * Auto-generate lineage entry for any block mutation
 * ALL mutations must go through this service
 */
export class LineageService {
  /**
   * Create lineage entry for block creation
   */
  createEntry(
    actor: LineageActor,
    action: LineageEntry["action"],
    blockId: string,
    before?: Partial<Block>,
    after?: Partial<Block>,
    details?: string,
  ): LineageEntry {
    return {
      timestamp: new Date().toISOString(),
      actor,
      action,
      blockId,
      before,
      after,
      details,
    };
  }

  /**
   * Wrap mutation to auto-generate lineage
   */
  withLineage<T extends Block>(
    block: T,
    mutation: (block: T) => Partial<T>,
    actor: LineageActor,
    action: LineageEntry["action"],
  ): T {
    const before = { ...block };
    const changes = mutation(block);
    const after = { ...block, ...changes };

    const entry = this.createEntry(actor, action, block.id, before, after);

    return {
      ...after,
      lineage: [...(block.lineage || []), entry],
    };
  }
}
```

**Meta-Prompt Rule:**

````
LINEAGE TRACKING REQUIREMENTS:

EVERY block mutation MUST create LineageEntry:
□ timestamp (ISO 8601)
□ actor (type: "ai" | "user", id, name, confidence for AI)
□ action (one of 18 types, see docs/data-schemas.md:2289-2292)
□ blockId (block being changed)
□ before (state before change, partial object)
□ after (state after change, partial object)
□ details (optional human-readable description)

18 ACTION TYPES:
1. created
2. deleted
3. modified_geometry
4. modified_content
5. modified_role
6. modified_language
7. split
8. merged
9. reordered
10. marked_needs_review
11. reviewed
12. restored
13. inline_reference_added
14. inline_reference_removed
15. inline_reference_updated
16. footnote_linked
17. footnote_unlinked
18. cross_page_reference_added

USAGE:
```typescript
// ❌ WRONG - direct mutation
block.geometry.x = 100;

// ✅ CORRECT - use lineage service
const updatedBlock = lineageService.withLineage(
  block,
  (b) => ({ geometry: { ...b.geometry, x: 100 } }),
  currentUser,
  'modified_geometry'
);
````

REFERENCE: docs/data-schemas.md:2256-2406

DO NOT:

- ❌ Allow direct mutations without lineage
- ❌ Skip lineage entries for "minor" changes
- ❌ Forget to include before/after values
- ❌ Use action types not in the 18 defined types

```

---

## Phase 7: Test-Driven Development Checklist

**Goal:** Enforce test coverage before implementation

### 7.1 TDD Workflow

**Meta-Prompt Rule:**
```

TEST-DRIVEN DEVELOPMENT WORKFLOW:

FOR EVERY NEW FEATURE:

1. ✅ Write test cases FIRST (based on docs/test-specifications.md)
   - Positive cases (happy path)
   - Negative cases (error handling)
   - Edge cases (empty, null, boundaries)

2. ✅ Run tests (should FAIL initially - red)

3. ✅ Implement minimal code to pass tests (green)

4. ✅ Refactor if needed (keep tests green)

5. ✅ Add integration tests if feature touches multiple services

COVERAGE REQUIREMENTS:

- Minimum: 80% code coverage
- Preferred: 85%+ code coverage
- Critical paths: 100% coverage (validation, security, algorithms)

TEST CATEGORIES (from test-specifications.md):

- Unit tests (42%): Business logic, utilities, conversions
- Integration tests (31%): API workflows, GitHub, R2, AI
- E2E tests (19%): User flows (upload → process → annotate → export)
- Performance tests (3%): <100ms interaction latency
- Security tests (4%): Prompt injection, XSS, CSRF

REFERENCE: docs/test-specifications.md (206 test cases defined)

DO NOT:

- ❌ Write code before tests
- ❌ Skip negative test cases
- ❌ Accept <80% coverage
- ❌ Mock everything (prefer integration tests)

````

---

## Implementation Order (Recommended)

### Week 1: Foundation
1. ✅ Set up Zod schemas (validation-first)
2. ✅ Create sanitization utilities (security)
3. ✅ Implement coordinate conversion (algorithms)
4. ✅ Set up error handling types

### Week 2: Services
5. ✅ Implement lineage service (version tracking)
6. ✅ Implement inline reference service (character offsets)
7. ✅ Create AI security wrapper (prompt injection prevention)
8. ✅ Add performance monitoring

### Week 3: Integration
9. ✅ Wire up validation to API endpoints
10. ✅ Add error handling to all services
11. ✅ Test end-to-end with real data
12. ✅ Configure Lighthouse CI

### Week 4: Verification
13. ✅ Run security tests (prompt injection, XSS)
14. ✅ Run performance tests (<100ms latency)
15. ✅ Verify 80%+ test coverage
16. ✅ Document meta-prompts for future development

---

## Critical Files to Create

### Validation & Security
- [ ] `src/lib/validation/schemas.ts` (Zod schemas)
- [ ] `src/lib/validation/validators.ts` (validation utilities)
- [ ] `src/lib/server/aiSecurity.ts` (AI API sanitization)
- [ ] `src/lib/server/sanitization.ts` (user input sanitization)

### Algorithms
- [ ] `src/lib/services/inlineReferenceService.ts` (character offsets)
- [ ] `src/lib/utils/coordinateConversion.ts` (pixel ↔ normalized)

### Version Tracking
- [ ] `src/lib/services/lineageService.ts` (auto-generate lineage)

### Error Handling
- [ ] `src/lib/errors/AppError.ts` (custom error types)
- [ ] `src/lib/errors/errorHandler.ts` (error handling strategy)

### Performance
- [ ] `.lighthouserc.json` (performance budgets)
- [ ] `src/lib/utils/performanceMonitor.ts` (latency tracking)

### Testing
- [ ] All corresponding `.test.ts` files for above
- [ ] `tests/e2e/` directory (E2E tests)

---

## Verification Checklist

### ✅ Phase 1 Complete When:
- [ ] All Zod schemas match TypeScript interfaces
- [ ] Validation tests cover positive + negative + edge cases
- [ ] API endpoints use schema.parse() at boundaries

### ✅ Phase 2 Complete When:
- [ ] Character offset algorithm passes all 4 case tests
- [ ] Multi-byte character tests pass (Sanskrit/Hindi)
- [ ] Coordinate conversion round-trip tests pass

### ✅ Phase 3 Complete When:
- [ ] All AI API calls use sanitizeForAI()
- [ ] All user text uses sanitizeUserText()
- [ ] Prompt injection tests pass

### ✅ Phase 4 Complete When:
- [ ] Lighthouse scores meet budgets (>90 performance)
- [ ] Annotation editor <100ms interaction latency
- [ ] No premature optimization (virtualization only if >100 blocks)

### ✅ Phase 5 Complete When:
- [ ] All errors use custom error types
- [ ] Error messages are user-friendly
- [ ] Retry logic works with exponential backoff

### ✅ Phase 6 Complete When:
- [ ] All mutations use lineage service
- [ ] Version history complete for all changes
- [ ] Before/after values captured correctly

### ✅ Phase 7 Complete When:
- [ ] Test coverage >80% (85%+ preferred)
- [ ] All critical paths have 100% coverage
- [ ] E2E tests pass for main user flows

---

## Meta-Prompt Template for Future Features

When implementing any new feature:

```markdown
## Feature: [Name]

### Pre-Implementation Checklist
- [ ] Read specification: [link to docs]
- [ ] Identify security risks (STRIDE analysis)
- [ ] Identify performance targets
- [ ] Identify validation requirements

### Implementation Order
1. Write Zod schema (if accepts user input)
2. Write tests (TDD approach)
3. Implement with lineage tracking (if mutates state)
4. Add error handling
5. Verify performance (<100ms if interactive)

### Validation Rules
- Input validation: [specify]
- Output validation: [specify]
- Sanitization: [specify]

### Security Checks
- [ ] Sanitize user input
- [ ] Validate AI responses
- [ ] Prevent XSS
- [ ] Prevent prompt injection

### Performance Checks
- [ ] Interaction latency <100ms
- [ ] Lighthouse score >90
- [ ] No unnecessary re-renders

### Testing Requirements
- Unit tests: [specify]
- Integration tests: [specify]
- E2E tests: [specify]
- Security tests: [specify]
````

---

## Success Criteria

This meta-prompting workflow is successful when:

1. ✅ **Zero hallucinations** in critical algorithms (character offsets, coordinate conversion)
2. ✅ **100% validation coverage** at API boundaries
3. ✅ **Zero prompt injection vulnerabilities** (all AI inputs sanitized)
4. ✅ **<100ms interaction latency** maintained as codebase grows
5. ✅ **80%+ test coverage** across all modules
6. ✅ **Complete lineage tracking** for all state mutations
7. ✅ **User-friendly error messages** (no technical jargon)
8. ✅ **Consistent patterns** (no drift from documented architecture)

---

## References

- `docs/data-schemas.md` - Schema definitions, algorithms, validation rules
- `docs/security-threat-model.md` - STRIDE threat analysis
- `docs/security-prompt-injection.md` - Prompt injection prevention
- `docs/security-development-workflow.md` - 3-layer defense
- `docs/performance-requirements.md` - Performance targets
- `docs/annotation-editor-implementation-plan.md` - Architecture decisions
- `docs/test-specifications.md` - 206 test cases
- `CLAUDE.md` - Coding standards and conventions
- `REQUIREMENTS.md` - Complete requirements
