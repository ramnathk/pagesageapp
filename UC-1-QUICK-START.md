# UC-1 Quick Start (Minimal Environment Setup)

**⏱ Time to complete UC-1: ~30-45 minutes**

- Manual setup (GitHub OAuth, PAT, JWT): ~15-20 minutes
- Running tests: ~5 minutes
- Troubleshooting (if needed): ~10-20 minutes

---

## TL;DR - 3 Steps

### 1️⃣ Set Up Environment (15-20 minutes)

Follow `docs/uc-1-setup-guide.md` manually:

```bash
# 1. Create GitHub OAuth app at https://github.com/settings/developers
# 2. Create Personal Access Token at https://github.com/settings/tokens
# 3. Generate JWT secret
openssl rand -base64 32

# 4. Create .env.local with all variables
```

**What you'll create:**

- 1 GitHub OAuth app
- 1 GitHub Personal Access Token (PAT)
- 1 JWT secret (locally generated)
- `.env.local` file with all variables

**Cost: Free** (no cloud APIs needed for UC-1)

### 2️⃣ Verify Setup (5 minutes)

```bash
npm run verify-setup
```

You should see:

```
✓ Google Cloud configured
✓ Document AI configured
✓ Gemini API configured
✓ R2 configured
✓ GitHub configured
```

### 3️⃣ Run Tests (5 minutes)

```bash
npm test -- tests/uc-1-setup.test.ts
```

Expected result:

```
✓ 9 tests passed
✓ Environment variables: validated
✓ GitHub OAuth: configured
✓ GitHub PAT: configured
✓ JWT: secure
```

---

## Detailed Manual Setup (Step-by-Step)

### GitHub OAuth App (5 minutes)

1. Go to https://github.com/settings/developers
2. Click **New OAuth App**
3. Fill in:
   - Application name: `PageSage (Development)`
   - Homepage URL: `http://localhost:5173`
   - Authorization callback URL: `http://localhost:5173/auth/callback`
4. Click **Register Application**
5. Copy **Client ID** and generate **Client Secret**

### GitHub Personal Access Token (3 minutes)

1. Go to https://github.com/settings/tokens
2. Click **Generate new token** (classic)
3. Name: `PageSage Development`
4. Scopes: **repo** + **user:email**
5. Click **Generate Token**
6. Copy token (starts with `ghp_`)

### Generate JWT Secret & Create .env.local

```bash
# macOS/Linux
JWT_SECRET=$(openssl rand -base64 32)
echo $JWT_SECRET

# Windows PowerShell
[Convert]::ToBase64String([System.Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
```

Then create `.env.local` in project root:

```bash
# GitHub OAuth
GITHUB_CLIENT_ID=Ov23...your_id
GITHUB_CLIENT_SECRET=your_secret_here
GITHUB_CALLBACK_URL=http://localhost:5173/auth/callback

# GitHub API
GITHUB_TOKEN=ghp_your_token_here
GITHUB_ORG=pagesage-books

# Session
JWT_SECRET=<paste_generated_secret_here>
JWT_EXPIRY=604800

# Application
PUBLIC_URL=http://localhost:5173
NODE_ENV=development
```

---

## Test Suites

### Run All UC-1 Tests

```bash
npm test -- tests/uc-1-setup.test.ts
```

### Run Specific Test Category

```bash
# Environment variables
npm test -- tests/uc-1-setup.test.ts -t "Environment"

# GitHub OAuth setup
npm test -- tests/uc-1-setup.test.ts -t "GitHub OAuth"

# GitHub PAT
npm test -- tests/uc-1-setup.test.ts -t "Personal Access Token"

# JWT configuration
npm test -- tests/uc-1-setup.test.ts -t "JWT"
```

### Run with Verbose Output

```bash
npm test -- tests/uc-1-setup.test.ts --reporter=verbose
```

---

## What Each Test Validates

| Test       | What                         | Expected                         |
| ---------- | ---------------------------- | -------------------------------- |
| **AC-1.1** | Environment variables        | All required vars present        |
| **AC-1.2** | GitHub OAuth Client ID       | Format starts with "Ov23"        |
| **AC-1.3** | GitHub OAuth Client Secret   | Present and sufficient length    |
| **AC-1.4** | GitHub Callback URL          | Configured correctly             |
| **AC-1.5** | GitHub Personal Access Token | Format starts with "ghp\_"       |
| **AC-1.6** | JWT Secret                   | Minimum 32 characters            |
| **AC-1.7** | JWT Expiry                   | Reasonable value (e.g., 604800)  |
| **AC-1.8** | Session Configuration        | PUBLIC_URL and NODE_ENV set      |
| **AC-1.9** | Deferred Testing Note        | R2, Document AI, Gemini deferred |

---

## Expected Results (When Tests Pass ✅)

### Environment Setup

```
GitHub OAuth:
  • Client ID: Ov23... ✓
  • Client Secret: configured ✓
  • Callback URL: http://localhost:5173/auth/callback ✓

GitHub API:
  • Personal Access Token: ghp_... ✓
  • Scopes: repo, user:email ✓

Session:
  • JWT Secret: 32+ chars ✓
  • JWT Expiry: 604800 (7 days) ✓
  • PUBLIC_URL: http://localhost:5173 ✓
  • NODE_ENV: development ✓
```

### Cost Summary

```
UC-1 validation: $0 ✓
(No API calls made during UC-1)

Future costs deferred:
  • UC-4 (R2): ~$0.01/book
  • UC-8 (AI): ~$2.30/book
```

---

## Common Issues & Fixes

### "GITHUB_CLIENT_ID not found"

```bash
# Create GitHub OAuth app
# https://github.com/settings/developers → New OAuth App
# Client ID should start with "Ov23..."
npm run verify-setup
```

### "GITHUB_TOKEN not found"

```bash
# Create GitHub Personal Access Token
# https://github.com/settings/tokens → Generate new token (classic)
# Token should start with "ghp_"
# Make sure scopes include "repo" and "user:email"
```

### "JWT_SECRET too short"

```bash
# Generate new secret with minimum 32 characters
openssl rand -base64 32

# Copy entire output to .env.local as JWT_SECRET value
```

### "NODE_ENV not configured"

```bash
# Add to .env.local
NODE_ENV=development
PUBLIC_URL=http://localhost:5173
```

### "Restart dev server"

```bash
# After modifying .env.local, restart SvelteKit:
npm run dev

# Environment changes are loaded when dev server starts
```

---

## Files Created/Updated

```
✅ tests/uc-1-setup.test.ts              (9 test cases - REFACTORED)
✅ src/lib/server/test-utils.ts          (Test helpers - UC-1 uses 2)
✅ src/lib/server/document-ai.ts         (Created, tested in UC-8)
✅ src/lib/server/gemini-classifier.ts   (Created, tested in UC-8)
✅ src/lib/server/r2.ts                  (Created, tested in UC-4)
✅ src/lib/server/github.ts              (Created, tested in UC-2)
✅ docs/uc-1-setup-guide.md              (REFACTORED - minimal setup)
✅ UC-1-IMPLEMENTATION-SUMMARY.md        (REFACTORED - minimal scope)
✅ UC-1-QUICK-START.md                   (REFACTORED - quick ref)
```

---

## Next: UC-2 (After UC-1 Passes) ✅

Once all 9 UC-1 tests pass:

**UC-2: GitHub Authentication**

- Implement OAuth login/logout (uses credentials from UC-1)
- Create user session management (uses JWT secret from UC-1)
- Build login/logout UI
- Test with real GitHub login

**Coming up:**

- UC-3: Project Management
- UC-4: PDF Upload (will add R2 credentials)
- UC-8: AI Layout Detection (will add Document AI/Gemini credentials)

---

## Success Checklist ✅

- [ ] GitHub OAuth app created
- [ ] GitHub Personal Access Token created
- [ ] JWT secret generated (32+ characters)
- [ ] `.env.local` file created with all 8-9 variables
- [ ] `npm run verify-setup` shows all green
- [ ] `npm test -- tests/uc-1-setup.test.ts` passes (9 tests)
- [ ] Test output shows "9 passed | 0 failed"
- [ ] No API calls made (cost: $0)
- [ ] Ready to proceed with UC-2

**When all checked ✅ → UC-1 COMPLETE → Move to UC-2**

---

## Resources

- **Setup Guide:** `docs/uc-1-setup-guide.md`
- **Implementation Summary:** `UC-1-IMPLEMENTATION-SUMMARY.md`
- **Test Code:** `tests/uc-1-setup.test.ts`
- **GitHub OAuth Docs:** https://docs.github.com/en/developers/apps/building-oauth-apps
- **GitHub REST API:** https://docs.github.com/en/rest
- **SvelteKit Environment Variables:** https://kit.svelte.dev/docs/env-static-private

---

## Support

**If UC-1 tests fail:**

1. Check `docs/uc-1-setup-guide.md` → Troubleshooting section
2. Run with verbose: `npm test -- tests/uc-1-setup.test.ts --reporter=verbose`
3. Verify setup: `npm run verify-setup`
4. Check individual test categories:
   ```bash
   npm test -- tests/uc-1-setup.test.ts -t "Environment"
   npm test -- tests/uc-1-setup.test.ts -t "GitHub"
   npm test -- tests/uc-1-setup.test.ts -t "JWT"
   ```

**All 9 tests passing and ready for UC-2?** 🚀
