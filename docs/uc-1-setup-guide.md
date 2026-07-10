# UC-1: Environment Setup & Validation Guide

**Status:** ✅ Ready to Execute  
**Timeline:** ~30-45 minutes  
**Objective:** Validate environment variables and GitHub OAuth configuration are correct

---

## Overview

UC-1 is the **foundation** for PageSage. It validates that:

1. ✅ **All required environment variables** are configured
2. ✅ **GitHub OAuth credentials** are properly formatted
3. ✅ **JWT secret** is securely configured
4. ✅ **GitHub Personal Access Token** has correct permissions
5. ✅ **Session configuration** is complete

**Note:** Advanced API testing (Document AI, Gemini, R2) is deferred to later UCs:

- Document AI integration testing → UC-8 (AI Layout Detection)
- Gemini classification testing → UC-8 (AI Layout Detection)
- R2 upload/download testing → UC-4 (PDF Upload)

## Manual Setup (Do This First)

### Step 1: GitHub OAuth App Setup

**Time: ~10 minutes**

OAuth allows users to log in with GitHub. We configure this in UC-1 even though it's used starting in UC-2.

#### 1.1 Create OAuth App

1. Go to https://github.com/settings/developers
2. Click **New OAuth App**
3. Fill in:
   - **Application name:** `PageSage (Development)`
   - **Homepage URL:** `http://localhost:5173`
   - **Authorization callback URL:** `http://localhost:5173/auth/callback`
4. Click **Register Application**
5. Copy and save:
   - **Client ID** (should start with `Ov23...`)
   - **Client Secret** (keep this secret!)

#### 1.2 Update `.env.local`

```bash
# GitHub OAuth
GITHUB_CLIENT_ID=Ov23...your_client_id
GITHUB_CLIENT_SECRET=your_secret_here
GITHUB_CALLBACK_URL=http://localhost:5173/auth/callback
```

---

### Step 2: GitHub Personal Access Token

**Time: ~5 minutes**

PAT is used for backend operations like creating repositories.

#### 2.1 Create Personal Access Token

1. Go to https://github.com/settings/tokens
2. Click **Generate new token** (classic)
3. Name: `PageSage Development`
4. Scopes: Select:
   - ✅ **repo** (all)
   - ✅ **user:email**
5. Click **Generate Token**
6. Copy the token (starts with `ghp_`)

#### 2.2 Update `.env.local`

```bash
# GitHub API
GITHUB_TOKEN=ghp_...your_token_here
GITHUB_ORG=pagesage-books  # Optional
```

---

### Step 3: Generate JWT Secret

**Time: ~2 minutes**

```bash
# macOS/Linux:
openssl rand -base64 32

# Or Node.js:
node -e "console.log(require('crypto').randomBytes(32).toString('base64'))"
```

Add to `.env.local`:

```bash
# Session Management
JWT_SECRET=your_generated_secret_here
JWT_EXPIRY=604800  # 7 days in seconds
```

**Important:** JWT_SECRET should be:

- At least 32 characters
- Base64 encoded
- Unique per environment
- Never committed to git

---

### Step 4: Final `.env.local` Checklist for UC-1

Your `.env.local` should now have (UC-1 only):

```bash
# GitHub OAuth (needed for UC-2 auth)
GITHUB_CLIENT_ID=Ov23...✓
GITHUB_CLIENT_SECRET=✓
GITHUB_CALLBACK_URL=http://localhost:5173/auth/callback

# GitHub API (needed for backend operations)
GITHUB_TOKEN=ghp_...✓
GITHUB_ORG=pagesage-books  # Optional

# Session Management (needed for UC-1 JWT validation)
JWT_SECRET=✓ (minimum 32 chars, base64)
JWT_EXPIRY=604800  # 7 days in seconds

# Application Configuration (needed for UC-1)
PUBLIC_URL=http://localhost:5173
NODE_ENV=development
```

**Future additions (not needed for UC-1):**

- `GOOGLE_DOCUMENT_AI_PROJECT_ID` → Added in UC-8 (AI Layout Detection)
- `GOOGLE_DOCUMENT_AI_PROCESSOR_ID` → Added in UC-8 (AI Layout Detection)
- `GOOGLE_AI_API_KEY` → Added in UC-8 (AI Layout Detection)
- `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, etc. → Added in UC-4 (PDF Upload)

---

## Automated Setup (Optional)

Instead of manual setup, you can use the bootstrap script for future UCs:

```bash
npm run bootstrap
```

This interactive script guides through more complex setups (Document AI, R2, etc.).

---

## Running UC-1 Tests

### Prerequisites

1. ✅ Manual setup complete (GitHub OAuth, PAT, JWT secret configured)
2. ✅ `.env.local` file created with all required variables

### Run All UC-1 Tests

```bash
npm test -- tests/uc-1-setup.test.ts
```

### Run Specific Test Categories

```bash
# Test environment variables
npm test -- tests/uc-1-setup.test.ts -t "Environment"

# Test GitHub OAuth setup
npm test -- tests/uc-1-setup.test.ts -t "GitHub OAuth"

# Test GitHub PAT
npm test -- tests/uc-1-setup.test.ts -t "Personal Access Token"

# Test JWT configuration
npm test -- tests/uc-1-setup.test.ts -t "JWT"
```

### Verify Setup

```bash
npm run verify-setup
```

This checks:

- ✅ All required environment variables present
- ✅ All credentials in valid format
- ✅ GitHub OAuth credentials properly formatted
- ✅ GitHub PAT permission format
- ✅ JWT secret security requirements

---

## Expected Test Results

### ✅ Passing UC-1 (Minimal)

If all tests pass, you'll see:

```
✓ AC-1.1: Environment Variables Present
✓ AC-1.2: GitHub OAuth Client ID Format
✓ AC-1.3: GitHub OAuth Client Secret
✓ AC-1.4: GitHub Callback URL Configured
✓ AC-1.5: GitHub Personal Access Token Present
✓ AC-1.6: JWT Secret Configured
✓ AC-1.7: JWT Expiry Configured
✓ AC-1.8: PUBLIC_URL and NODE_ENV Configured
✓ AC-1.9: Deferred Testing Note (R2, Document AI, Gemini)

Tests:  9 passed | 0 failed
```

**Note:** UC-1 validates environment setup only. Advanced API testing (Document AI, Gemini, R2) is performed in later UCs.

### ❌ Common UC-1 Failures

#### "GITHUB_CLIENT_ID not found"

```bash
# Solution: Verify you created GitHub OAuth app and got Client ID
# Should start with "Ov23..."
npm run verify-setup
```

#### "GITHUB_TOKEN not found or has wrong format"

```bash
# Solution: Verify you created Personal Access Token
# Should start with "ghp_"
# Token must have "repo" and "user:email" scopes
```

#### "JWT_SECRET too short or invalid"

```bash
# Solution: Generate new secret with minimum 32 characters
# macOS/Linux:
openssl rand -base64 32

# Copy to .env.local
JWT_SECRET=<your_generated_secret>
```

#### "NODE_ENV not set"

```bash
# Add to .env.local:
NODE_ENV=development
PUBLIC_URL=http://localhost:5173
```

---

## Cost Breakdown

### UC-1 Setup Phase

UC-1 has **no API costs**. All required services have free tiers:

- GitHub OAuth: Free (unlimited apps)
- GitHub PAT: Free (unlimited tokens)
- JWT generation: Free (local only)
- **Total: $0**

### Future UC Costs

Cost accumulates when we add APIs in later UCs:

- **UC-4 (PDF Upload):** R2 storage (~$0.01/book)
- **UC-8 (AI Layout Detection):** Document AI (~$2.10/book) + Gemini (~$0.19/book)
- **Total per 700-page book: ~$2.30**

---

## Troubleshooting

### GitHub OAuth token creation issues

**"Client ID should start with Ov23..."**

- If you see a different format, you might have created a GitHub App instead of OAuth App
- Go to https://github.com/settings/developers and check "OAuth Apps" not "GitHub Apps"

**"Can't find Client Secret"**

- GitHub regenerates Client Secret after you navigate away
- Go back to your OAuth App page and click "Generate a new client secret"
- Store it securely immediately

### GitHub PAT token issues

**"Token expired"**

- GitHub PATs expire after 1 year by default
- Go to https://github.com/settings/tokens and create a new one
- Update `.env.local` with new token

**"Token doesn't have right permissions"**

- Verify token has at least `repo` and `user:email` scopes
- If missing scopes, create a new token with correct scopes
- Old tokens can't have scopes added; must regenerate

### JWT secret issues

**"JWT_SECRET too short"**

- Must be at least 32 characters
- Generate with: `openssl rand -base64 32`
- Paste entire output into `.env.local`

**"Invalid base64"**

- Use the exact output from openssl command
- Don't manually edit or truncate
- Test with: `echo "your_secret" | base64 --decode`

### Environment variable issues

**"Variable not found" errors**

- Verify `.env.local` is in project root (same directory as `package.json`)
- SvelteKit automatically loads `.env.local`
- Restart dev server after adding new variables
- Check file isn't git-ignored (it should be)

---

## Next Steps After UC-1

Once UC-1 passes ✅:

1. **UC-2:** GitHub Authentication
   - Implement OAuth login/logout (uses credentials configured in UC-1)
   - Test user session management
   - Build login/logout UI

2. **UC-3:** Project Management
   - Create project form
   - Test GitHub repo creation with PAT

3. **UC-4:** PDF Upload
   - Add R2 setup to `.env.local`
   - Implement file upload to R2
   - Test PDF validation

4. **UC-8:** AI Layout Detection
   - Add Document AI/Gemini setup to `.env.local`
   - Implement AI integration
   - Test on real manuscripts

5. **UC-6, UC-7, UC-9+:** PDF Processing, Annotation Editor, Export

---

## References

- [GitHub OAuth Documentation](https://docs.github.com/en/developers/apps/building-oauth-apps)
- [GitHub REST API](https://docs.github.com/en/rest)
- [SvelteKit Environment Variables](https://kit.svelte.dev/docs/env-static-private)

---

**Status:** ✅ Ready to Execute (Minimal UC-1 with 9 Tests)  
**Last Updated:** 2025-01-27 (Refactored for minimal scope)  
**Maintained by:** PageSage Team
