# PageSage Milestones & Acceptance Criteria

**Quick Reference:** Clear success criteria for each development milestone
**Full Details:** See [REQUIREMENTS.md](REQUIREMENTS.md)

---

## Milestone 1: Auth + Upload + View (Weeks 1-2)

**Goal:** User can log in, upload PDFs, see what's been uploaded, log out

### What You'll Be Able To Do

- ✅ Visit http://localhost:5173 and see landing page
- ✅ Click "Login with GitHub" and authenticate via OAuth
- ✅ See your profile (avatar, name, username) in header
- ✅ Click "Create New Project" and fill in form (title, authors, languages)
- ✅ Submit form → project created with GitHub repository
- ✅ See project in your project list at /projects
- ✅ Click project → view dashboard with all metadata
- ✅ Click "Upload PDF" and select file (drag-and-drop or file picker)
- ✅ Watch upload progress bar (0-100%)
- ✅ See PDF info on dashboard after upload (filename, size, date, SHA-256)
- ✅ Click "Logout" and return to landing page

### Acceptance Criteria Summary

#### Authentication

**Pass if:**

- Login with GitHub works (OAuth flow complete)
- JWT session created and persists across refreshes
- Protected routes redirect to login when not authenticated
- Logout clears session and redirects home

**Fail if:**

- User denies OAuth → no error handling
- Expired JWT → no redirect to login
- Unauthenticated access to /projects → allowed (security issue)

#### Project Management

**Pass if:**

- Can create project with valid metadata
- Unique project ID generated (no collisions)
- GitHub repository created automatically
- metadata.json committed to repo
- Project appears in list immediately
- Project detail page shows all info

**Fail if:**

- Empty title accepted (validation missing)
- No languages selected → project created anyway
- GitHub API failure → no error message
- Duplicate project ID possible

#### PDF Upload

**Pass if:**

- PDF < 500MB uploads successfully to R2
- Upload progress bar shows accurate progress
- SHA-256 checksum calculated
- Project metadata updated in GitHub
- Status changes to "uploaded"

**Fail if:**

- File >500MB accepted (validation missing)
- Non-PDF file uploaded (no type checking)
- Corrupted PDF not detected
- No retry on network failure
- Duplicate upload without warning

#### Project Dashboard

**Pass if:**

- All metadata displayed correctly
- PDF information shown
- Status badge accurate
- GitHub and R2 links work
- Action buttons change based on state

**Fail if:**

- Non-existent project ID → no 404 page
- Unauthorized access allowed (security issue)
- Missing fields cause errors (no graceful handling)

### Definition of Done

- [ ] All positive tests pass
- [ ] All negative tests handled gracefully
- [ ] No console errors
- [ ] TypeScript checks pass
- [ ] Code reviewed and committed

---

## Milestone 2: PDF Processing + Quality Comparison (Weeks 3-4)

**Goal:** Split PDFs into pages, conditionally enhance images, compare before/after

### What You'll Be Able To Do

- ✅ Open project with uploaded PDF
- ✅ Click "Start Processing" button
- ✅ Watch real-time progress in UI:
  - "Triggering workflow..." (0%)
  - "Splitting PDF... 350/700 pages" (25%)
  - "Analyzing quality..." (40%)
  - "Preprocessing page 200/700" (if enabled) (50-75%)
  - "Processing complete!" (100%)
- ✅ See quality analysis report:
  - 5 sample pages with metrics (skew, contrast, brightness, noise)
  - Overall quality rating (excellent/good/fair/poor)
  - Recommendation (skip/optional/recommended preprocessing)
- ✅ Make decision: Click "Enable Preprocessing" or "Skip"
- ✅ View before/after comparison:
  - Side-by-side original vs enhanced images
  - Toggle to swap views
  - Quality metrics overlay
  - Navigate through 5 sample pages
- ✅ Browse all processed pages (thumbnails or list)
- ✅ See processing status: "Processing complete - 700 pages ready"

### Acceptance Criteria Summary

#### GitHub Actions Workflow

**Pass if:**

- Workflow triggers from UI within 30 seconds
- Progress updates stream via SSE
- Workflow runs 15-20 minutes without timeout
- Results stored in R2 and GitHub
- Completion detected automatically

**Fail if:**

- GitHub API fails with no retry
- Workflow timeout before completion
- No progress updates shown
- Results not accessible after completion

#### PDF Splitting

**Pass if:**

- PDF downloads from R2 successfully
- Split into correct number of page images
- All images are 300 DPI PNG
- All pages uploaded to R2
- Page metadata created for each page in GitHub
- Project metadata updated with accurate page count
- Progress emitted every 50 pages

**Fail if:**

- Corrupted PDF not detected early
- 0-page or >2000-page PDF accepted
- Wrong DPI or format
- Upload failures not retried
- Incomplete metadata

#### Quality Check

**Pass if:**

- 5 samples selected from middle (25%, 40%, 50%, 60%, 75%)
- All metrics measured accurately (skew ±2°, contrast/brightness/noise valid)
- Quality rating computed correctly
- Recommendation matches sample quality
- User can enable or skip preprocessing
- Decision saved to metadata

**Fail if:**

- Samples selected from start/end only (not representative)
- Metrics calculation errors
- No recommendation shown
- User decision not saved
- <5 page books fail (should analyze all available)

#### Image Preprocessing (if enabled)

**Pass if:**

- Both original AND enhanced images stored in R2
- Deskew, color correction, noise reduction, border crop all applied
- Metadata tracks which preprocessing used
- Enhanced images visible in comparison UI

**Fail if:**

- Original images overwritten (not kept)
- Preprocessing fails silently
- Metadata doesn't track what was applied

#### Comparison UI

**Pass if:**

- Side-by-side display works
- Toggle swap view works
- Quality metrics visible
- Navigation through samples works

**Fail if:**

- Only shows one image
- Toggle doesn't work
- Metrics not displayed

### Definition of Done

- [ ] GitHub Actions workflow runs end-to-end
- [ ] All pages split and uploaded correctly
- [ ] Quality check accurate
- [ ] Preprocessing works (if enabled)
- [ ] Comparison UI functional
- [ ] SSE progress streaming works
- [ ] All error cases handled

---

## Milestone 3a: AI Integration + Read-Only View (Week 5)

**Goal:** Run AI layout detection, validate Gemini API integration, view annotations securely via presigned URLs

### What You'll Be Able To Do

- ✅ Click "Run AI Detection" on processed project
- ✅ Watch AI process all 700 pages (progress bar with cost tracking)
- ✅ See "AI Detection Complete - 700 pages analyzed"
- ✅ Click "View Page 1" → backend generates presigned URL → page image loads
- ✅ See page image with AI-detected bounding boxes overlaid (blue outlines)
- ✅ See box text, type, language, and confidence score on hover
- ✅ See confidence color coding (red <0.7, yellow 0.7-0.9, green >0.9)
- ✅ Scroll through pages (Next/Prev buttons) - fresh presigned URL generated for each
- ✅ See reading order numbers on boxes
- ✅ Zoom and pan the page image (view only)
- ✅ See cost tracker: "$2.45 / $100.00 (2.45%)" with breakdown
- ✅ See devanagari/hindi text extracted correctly (no mojibake)
- ✅ Know images are secure: presigned URLs expire in 60 minutes, can't be reused

### Acceptance Criteria Summary

#### Image Serving Security (Presigned URLs)

**Pass if:**

- Backend generates presigned URL for each page image (`GET /api/page/[pageIndex]/image`)
- Presigned URL valid for exactly 60 minutes (S3 signature expires)
- URL only returned after validating user authentication + project access
- Fresh presigned URL generated on every page load (no URL caching)
- R2 bucket remains PRIVATE (no public domain mapping)
- Leaked URLs become invalid after 60 minutes
- Cannot enumerate bucket contents (no listing enabled)
- Each presigned URL request logged with user attribution

**Fail if:**

- Images served directly from public R2 domain (security issue)
- Presigned URLs cached and reused (stale URL risk)
- Unauthenticated users can guess URLs
- No permission checks before generating URL
- Bucket is public (enumeration possible)
- URLs valid indefinitely (leaked URL risk)

#### AI Integration

**Pass if:**

- Page images retrieved via presigned URL from R2
- Bounding boxes returned with accurate coordinates
- Devanagari text extracted correctly (no mojibake)
- Content types detected (paragraph/heading/footnote OK)
- Languages identified
- Confidence scores provided (0-1 range)
- Reading order determined (top→bottom, left→right for multi-column)
- Results saved to page-NNN.json in GitHub
- API costs logged to costs.jsonl
- Version history entry created (changeType: 'ai_generated')

**Fail if:**

- Invalid API key not caught early
- Rate limit causes failure without retry
- Timeout >60s without error handling
- Malformed response crashes parser
- Devanagari text corrupted
- Reading order incorrect for multi-column layouts
- Presigned URL missing or invalid when calling AI API

#### Read-Only Viewer

**Pass if:**

- Page image displays at correct aspect ratio
- All bounding boxes render with correct positions
- AI boxes are blue outlines
- Hover shows box details (text, type, language, confidence)
- Confidence colors accurate (red/yellow/green)
- Next/Prev navigation works smoothly
- Zoom and pan work without affecting data
- 30-40 boxes render in <100ms
- Text readable (font size appropriate)

**Fail if:**

- Boxes don't align with image
- Hover details don't show
- Performance degrades with 40+ boxes
- Zoom/pan breaks coordinate display
- Page navigation broken

#### Cost Tracking

**Pass if:**

- Total cost displayed accurately
- Budget progress bar shows percentage
- Breakdown by operation type shown
- Costs update in real-time during processing
- Monthly budget tracked correctly
- Warning shown at >80% budget

**Fail if:**

- Costs not logged (missing entries)
- Aggregation incorrect
- No budget warning
- Cost display doesn't update

### Definition of Done

- [ ] All AI integration tests pass
- [ ] Read-only viewer fully functional
- [ ] Cost tracking accurate within $0.01
- [ ] Performance <100ms confirmed with 40 boxes
- [ ] Tested with real book (all 700 pages)
- [ ] All Devanagari text extracted correctly
- [ ] Version history tracking working

---

## Milestone 3b: Interactive Annotation Editor (Week 6)

**Goal:** Enable manual review and correction of AI-detected bounding boxes

### What You'll Be Able To Do

- ✅ Click "Edit Page 1" → open annotation editor
- ✅ See page image with AI-detected bounding boxes overlaid (blue outlines)
- ✅ Click a box to select it (outline thickens, sidebar populates)
- ✅ Drag box to move it
- ✅ Drag corner/edge handle to resize it
- ✅ Edit OCR text in sidebar textarea
- ✅ Change box type: Select "verse" | "commentary" | "footnote" | etc from dropdown
- ✅ Change box language: Select "sanskrit" | "hindi" | "english" | "iast" from dropdown
- ✅ Click "Delete" to remove incorrect box
- ✅ Click "Draw Mode" → click and drag to create new box for missed content
- ✅ Select box → click "Split Horizontal" or "Split Vertical" → box splits in two
- ✅ Shift+Click multiple boxes → click "Merge" → boxes combine into one
- ✅ Drag reading order numbers to reorder boxes
- ✅ See "Auto-saving..." after 30 seconds of editing
- ✅ Click "Save" button to force immediate save
- ✅ See "Last saved: 2 minutes ago" indicator
- ✅ Click "Next Page" → move to page 2 with all edits saved
- ✅ Scroll mouse wheel → zoom in/out (centered on cursor)
- ✅ Hold space + drag → pan around zoomed image
- ✅ Press arrow keys → move selected box 1 pixel
- ✅ Press Delete → delete selected box
- ✅ Press Ctrl+S → manual save
- ✅ Press Escape → deselect box
- ✅ Hover box → outline brightens
- ✅ Click "Version History" → see all edits with timestamps
- ✅ Click "Export" → download markdown file

### Acceptance Criteria Summary

#### SVG Glass Pane Rendering

**Pass if:**

- Page image displays at correct aspect ratio
- SVG overlay (glass pane) positioned exactly over image
- All bounding boxes render as SVG `<rect>` elements
- Confidence color coding works (red <0.7, yellow 0.7-0.9, green >0.9)
- Click detection works (select correct box)
- Selected box shows resize handles (8 handles: 4 corners + 4 edges)
- Hover effects work (outline brightens on hover)
- DOM shows all box data as SVG attributes (LLM-readable)
- Git diff shows box changes as text (not binary)
- 30-40 boxes render in <100ms
- No lag during interactions

**Fail if:**

- SVG doesn't align with image (coordinate mismatch)
- Selection doesn't work (can't click boxes)
- Dragging is laggy (>100ms delay)
- Resize handles missing or non-functional
- Box data not visible in DOM
- Confidence colors incorrect

#### Block Metadata Panel

**Pass if:**

- Selected block data populates panel
- Block role (verse/commentary/glossary_note/etc) dropdown shows all options
- Language dropdown works (sanskrit/hindi/english/iast)
- Text edits update block immediately
- Confidence score displayed with color indicator
- Normalized geometry values (0-1000) shown
- Block ID visible for reference
- Delete button shows confirmation dialog
- Lineage array visible (who created, who modified)

**Fail if:**

- Panel doesn't sync with selection
- Text edits don't update block
- Role/language dropdowns missing options
- Delete without confirmation (accidental deletion)
- Lineage array not visible
- No block selected → panel shows placeholder without message

#### Block Operations (Draw, Split, Merge)

**Pass if:**

- "Draw Mode" toggle enables new box creation
- Click-and-drag creates new SVG rectangle
- Preview rectangle shown during drawing
- New block created with default role ("other")
- Split Horizontal creates 2 blocks (top/bottom 50/50 of geometry)
- Split Vertical creates 2 blocks (left/right 50/50 of geometry)
- Merge combines selected blocks into one bounding rectangle
- Text concatenated in reading order for merged block
- Both original blocks preserved in lineage of merged block
- Reading order numbers update automatically after split/merge
- Shift+Click multi-selects blocks (SVG elements get `selected` class)

**Fail if:**

- Draw mode: single click creates box (should need drag)
- Preview rectangle doesn't appear during drawing
- Split doesn't update geometry correctly
- Merge loses text content
- Merge doesn't record lineage
- Reading order numbers don't update
- Multi-select doesn't work

#### Lineage & Version Tracking

**Pass if:**

- Each block has `lineage` array with all changes
- Lineage entries include: timestamp, actor, action, details
- Action types: created, modified_geometry, modified_content, modified_role, deleted, split, merged
- Before/after values captured for all changes
- User attribution captured (name, username, GitHub ID)
- "Created by AI" blocks show confidence + reason
- Lineage visible in UI (Lineage Panel shows change history)
- Hover any block shows "Created by: X, Modified by: Y" tooltip
- Undo/Redo uses lineage array (reverts specific change, not whole file)

**Fail if:**

- Lineage array not populated
- Missing timestamp or actor info
- Before/after values missing for geometry changes
- No distinction between AI and user edits
- Lineage not visible in UI
- Undo reverts entire page instead of single change

#### Navigation & Polish

**Pass if:**

- Next/Prev buttons work
- Page jump input works
- Mouse wheel zooms (centered on cursor)
- Space+drag pans
- All keyboard shortcuts work:
  - Arrows move 1px
  - Delete removes box
  - Ctrl+S saves
  - Escape deselects
- Confidence colors accurate (red/yellow/green)
- Hover effects work
- 30-40 boxes render smoothly

**Fail if:**

- Navigation broken (can't move between pages)
- Zoom doesn't center on cursor
- Pan doesn't work
- Keyboard shortcuts conflict with text editing
- Performance degrades with many boxes

#### Export & Markdown

**Pass if:**

- Export button generates markdown file
- Markdown includes all boxes with text, type, language
- Reading order preserved in output
- Coordinates included for reference
- File downloads successfully
- Format compatible with Quarto

**Fail if:**

- Export fails without error message
- Text content missing
- Reading order lost
- Generated markdown invalid

### Definition of Done

- [ ] SVG editor fully functional for all block operations
- [ ] Glass Pane overlay renders correctly with image
- [ ] Block lineage arrays tracking all changes
- [ ] Auto-save and version tracking working reliably
- [ ] Confidence color coding (red/yellow/green) accurate
- [ ] Performance <100ms confirmed with 40 blocks
- [ ] No memory leaks after 1 hour of editing
- [ ] Tested with real book (50+ pages, 100+ blocks)
- [ ] Can export to markdown successfully
- [ ] All keyboard shortcuts working (Delete, Escape, Ctrl+S)
- [ ] Git diffs show block changes as readable text
- [ ] Multi-select and operations (split/merge) working reliably
- [ ] Lineage Panel shows change history for each block
- [ ] Normalized coordinates (0-1000) used throughout

---

## Summary: You're Ready When...

### ✅ Milestone 1 Complete When:

You can log in, create a project, upload a PDF, see it on the dashboard, and log out - all working smoothly with no errors.

### ✅ Milestone 2 Complete When:

You can trigger processing, watch it split 700 pages, see quality analysis, decide on preprocessing, compare before/after images, and see "Processing Complete" status.

### ✅ Milestone 3a Complete When:

You can run AI detection on 700 pages, see boxes overlaid on page images in read-only viewer, view all box details, navigate pages, track costs - all working smoothly with no data loss.

### ✅ Milestone 3b Complete When:

You can open the editor, move/resize/edit/delete/draw/split/merge boxes, save changes with version history, navigate pages with zoom/pan, and export to markdown - all working smoothly.

### ✅ Post-MVP (Future):

- UC-13: Batch Process All Pages (process entire book at once)
- UC-14: Cost Tracking Dashboard (detailed usage analytics)
- UC-15: Export to Markdown (Quarto-compatible output)

---

## Critical Success Metrics

### Performance

- Annotation editor interaction (SVG): <100ms latency ✓
- Page load time: <2s ✓
- Auto-save debounce: 30s ✓
- SVG rendering: 30-40 blocks without lag ✓
- Coordinate normalization (0-1000): No performance penalty ✓

### Reliability

- All positive test cases pass ✓
- All negative test cases handled gracefully ✓
- No data loss scenarios ✓
- Lineage history complete and accurate ✓
- Git diffs show block changes as readable text (not binary) ✓
- Block role/language enums enforce semantic correctness ✓

### Cost

- Hosting: $0-2/month ✓
- API usage tracked accurately ✓
- Budget warnings work ✓
- Under $120/year total ✓

---

**Reference:** See [REQUIREMENTS.md](REQUIREMENTS.md) for complete implementation details and task checklists.
