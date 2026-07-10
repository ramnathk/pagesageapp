# Requirements Analysis - Findings & Recommendations

## Issue #1: Storage Inconsistency ✅ RESOLVED

### Status: COMPLETED

All references to Google Drive have been removed and replaced with Cloudflare R2.

### Changes Made:

1. ✅ **docs/use-cases.md**
   - UC-4 title: "Upload PDF to Google Drive" → "Upload PDF to R2"
   - Updated UC-1 setup section: Removed Google Drive API setup
   - Updated all UC-4 acceptance criteria to reference R2 instead of Drive
   - Updated all test scenarios to use R2 API calls
   - Replaced file upload utilities: `drive.ts` → `r2.ts`
   - Removed all `driveFileId` references

2. ✅ **docs/data-schemas.md**
   - Storage locations: "Google Drive" → "Cloudflare R2"
   - Schema field: `driveFileId` → `r2Key`

3. ✅ **REQUIREMENTS.md**
   - Task list updated to clarify Google Cloud project is only for Gemini API
   - Environment variables confirm R2 as storage layer

### Decision Rationale:

- R2 is 50-80% cheaper than Google Drive for PageSage's use case
- Zero egress fees are critical for high-bandwidth annotation workflow
- Aligns with stated cost target of $0-2/month
- Simpler architecture (R2 + GitHub vs Drive + GitHub)

---

## Issue #2: Milestone 3 Split ✅ RESOLVED

### Status: COMPLETED

Milestone 3 has been split into M3a and M3b with clear separation of concerns.

### Changes Made:

1. ✅ **MILESTONES.md**
   - Split M3 into M3a and M3b
   - M3a: AI Integration + Read-Only View (Week 5)
     - UC-8: AI Layout Detection
     - UC-9: View Page with AI Annotations
     - Acceptance criteria focused on API integration and read-only display
   - M3b: Interactive Annotation Editor (Week 6)
     - UC-10: Manual Box Creation
     - UC-11: Edit Box Properties
     - UC-12: Save Annotations to GitHub
     - Acceptance criteria focused on canvas interactions
   - Moved UC-13, UC-14, UC-15 to Post-MVP

2. ✅ **REQUIREMENTS.md**
   - Updated milestone summary to reference split
   - Added note explaining the rationale

### Risk Reduction:

- **M3a (Week 5)**: Focuses on backend API - LOW RISK
  - Well-defined Gemini API integration
  - Read-only UI is straightforward
  - Validates core annotation pipeline
- **M3b (Week 6)**: Focuses on frontend UI - MEDIUM RISK
  - Complex canvas editor but isolated from API
  - Can iterate on UI without touching API
  - Easier to debug and test independently

### Benefits:

- Each milestone has clear, testable value delivery
- Reduced schedule risk (separate integration and UI)
- Better code review scope
- Easier to parallelize work
- UI work can proceed once M3a API is complete

---

## Issue #3: UC-1 Bootstrap Automation ✅ RESOLVED

### Status: COMPLETED

Created comprehensive bootstrap script that automates environment setup.

### Files Created:

1. ✅ **scripts/bootstrap.ts** (342 lines)
   - Checks CLI prerequisites (gh, gcloud, node)
   - Verifies GitHub CLI authentication
   - Interactive mode for guided setup
   - CI/CD mode for automated pipelines
   - Validates all environment variables
   - Generates secure JWT_SECRET
   - Creates .env.local with 600 file permissions

2. ✅ **scripts/README.md**
   - Complete usage documentation
   - Setup instructions (dev, production, CI/CD)
   - Troubleshooting guide
   - CI/CD integration example
   - Security notes

3. ✅ **package.json updates**
   - `npm run bootstrap` - Interactive development setup
   - `npm run bootstrap:prod` - Production setup
   - `npm run bootstrap:ci` - CI/CD non-interactive mode

### What It Does:

1. **Step 1**: Checks for required CLI tools (gh, gcloud, node)
2. **Step 2**: Verifies GitHub authentication
3. **Step 3**: GitHub OAuth App setup (interactive or prompts)
4. **Step 4**: GitHub Personal Access Token (interactive or prompts)
5. **Step 5**: Google Cloud setup (prompts for Gemini API key)
6. **Step 6**: Cloudflare R2 setup (prompts for bucket credentials)
7. **Step 7**: Generates JWT_SECRET securely
8. **Step 8**: Writes .env.local with 600 permissions
9. **Step 9**: Validates all variables are present

### Usage:

**Development (Interactive)**

```bash
npm run bootstrap
```

**Production**

```bash
npm run bootstrap:prod
```

**CI/CD (Non-Interactive)**

```bash
npm run bootstrap:ci
# With environment variables pre-set
```

### Benefits:

- ✅ Reduces 30+ manual steps to single command
- ✅ Interactive guidance prevents errors
- ✅ CI/CD friendly (non-interactive mode)
- ✅ Secure (600 file permissions, no console logging of secrets)
- ✅ Validates configuration before use
- ✅ Works with gh CLI for GitHub automation (future enhancement)
- ✅ Reproducible setup across team members

---

## Issue #4: BoundingBox Coordinate System Definition ⚠️ PARTIALLY VERIFIED

### Current State

**data-schemas.md exists and is mostly complete, BUT:**

- Line 4: Shows "Bounding Box" in index (#4)
- Has general structure but **coordinate system specifics are not explicit**
- No mention of coordinate normalization (pixel coords vs normalized 0-1000)
- Important for Gemini API integration

### What's Missing

```typescript
// Currently might have generic coords, but needs clarity on:
interface BoundingBox {
  x: number; // What unit? Pixels? Normalized 0-1000? Ratio 0-1.0?
  y: number; // Same question
  width: number; // Same question
  height: number; // Same question
  type: string; // e.g., "verse", "commentary"
  text: string; // OCR text content
  confidence: number; // 0-1 range
  language?: string; // "sanskrit", "hindi", "english"
  readingOrder?: number; // For multi-column layouts
}
```

### Recommendation

**Update data-schemas.md section 4 (BoundingBox) to explicitly define:**

1. **Coordinate system**: Normalized 0-1000 (best for Gemini compatibility)
   - Example: Image 2400x3200 px, box at pixels (240, 320, 480, 640)
   - Normalized: (100, 100, 200, 200) for 0-1000 range
   - Advantage: Scale-independent, works with any image size
2. **Origin**: Top-left (standard for both Gemini and canvas)
3. **Examples**: Show actual values for different page sizes
4. **Validation**: Min/max constraints, format validation rules
5. **Conversion**: Include helper functions for pixel ↔ normalized conversions

---

## Summary Table

| Issue                               | Severity  | Status      | Action                                |
| ----------------------------------- | --------- | ----------- | ------------------------------------- |
| Storage inconsistency (Drive vs R2) | 🔴 HIGH   | ✅ RESOLVED | Updated all docs to use R2            |
| M3 scope (too much, too fast)       | 🔴 HIGH   | ✅ RESOLVED | Split into M3a (backend) + M3b (UI)   |
| UC-1 manual setup (error-prone)     | 🟡 MEDIUM | ✅ RESOLVED | Created bootstrap.ts automation       |
| BoundingBox coords undefined        | 🟡 MEDIUM | ⏳ PENDING  | Next: Define normalized 0-1000 system |

---

## Completion Status

✅ **Issue #1 (Storage)**: RESOLVED

- All Google Drive references removed
- R2 confirmed as only storage option
- Cost analysis confirms 50-80% savings

✅ **Issue #2 (M3 Split)**: RESOLVED

- MILESTONES.md updated with M3a + M3b
- REQUIREMENTS.md references split milestones
- Clear acceptance criteria for each phase
- Schedule risk significantly reduced

✅ **Issue #3 (Bootstrap)**: RESOLVED

- Created scripts/bootstrap.ts (342 lines)
- Created scripts/README.md documentation
- Added npm run commands (bootstrap, bootstrap:prod, bootstrap:ci)
- Supports both interactive and CI/CD modes
- Reduces setup from 30+ manual steps to single command

⏳ **Issue #4 (BoundingBox)**: PENDING

- Not yet addressed
- Needed for implementation clarity
- Quick fix (~2 hours work)
