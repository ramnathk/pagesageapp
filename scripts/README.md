# PageSage Scripts

Automation scripts for development, setup, and validation.

---

## Bootstrap Script

Automates the initial environment setup for PageSage development.

### Prerequisites

- **GitHub CLI** (`gh`) - Install from https://cli.github.com/
- **Google Cloud CLI** (`gcloud`) - Install from https://cloud.google.com/sdk/docs/install
- **Node.js 20+** - Install from https://nodejs.org/
- **GitHub Authentication** - Run `gh auth login` if not already authenticated

### Usage

#### Development Setup (Interactive)

```bash
npm run bootstrap
```

This will guide you through creating:

- GitHub OAuth app
- GitHub Personal Access Token
- Google Cloud project (Gemini API key)
- Cloudflare R2 bucket credentials

Then generates `.env.local` with all required environment variables.

#### Production Setup

```bash
npm run bootstrap -- --production
```

Same as above but sets `NODE_ENV=production` and uses production URLs.

#### CI/CD Setup (Non-Interactive)

```bash
npm run bootstrap -- --ci
```

Non-interactive mode for automated CI/CD pipelines. Requires all credentials to be provided via environment variables:

```bash
export GITHUB_CLIENT_ID=...
export GITHUB_CLIENT_SECRET=...
export GITHUB_TOKEN=...
export GOOGLE_AI_API_KEY=...
export R2_ACCESS_KEY_ID=...
export R2_SECRET_ACCESS_KEY=...
export R2_ACCOUNT_ID=...

npm run bootstrap -- --ci
```

### What It Does

1. **Checks Prerequisites** - Verifies gh, gcloud, and node are installed
2. **GitHub OAuth Setup** - Creates OAuth app or prompts for credentials
3. **GitHub PAT Setup** - Creates or prompts for personal access token
4. **Google Cloud Setup** - Prompts for Gemini API key
5. **R2 Setup** - Prompts for Cloudflare R2 bucket credentials
6. **Generates `.env.local`** - Writes all configuration to file
7. **Validates Setup** - Verifies all required variables are present

### Output

Creates `.env.local` with:

- `GITHUB_CLIENT_ID` / `GITHUB_CLIENT_SECRET`
- `GITHUB_TOKEN`
- `GOOGLE_AI_API_KEY`
- `R2_ACCESS_KEY_ID` / `R2_SECRET_ACCESS_KEY`
- `R2_BUCKET_NAME` / `R2_ACCOUNT_ID`
- `JWT_SECRET` (auto-generated)
- `PUBLIC_URL`

### Security

- `.env.local` is created with `600` permissions (owner read/write only)
- Never commit `.env.local` to git (already in `.gitignore`)
- Secrets are never printed to console
- Use `.env.example` as template, never commit secrets

### Troubleshooting

**GitHub CLI not authenticated**

```bash
gh auth login
npm run bootstrap
```

**Google Cloud CLI not installed**

```bash
# macOS
brew install --cask google-cloud-sdk

# Or download from https://cloud.google.com/sdk/docs/install
```

**R2 credentials rejected**

- Verify Account ID matches your Cloudflare account
- Check API token has "Edit" permissions
- Ensure bucket exists in R2

**Missing environment variables**

```bash
npm run verify-setup
```

---

## Verify Setup Script

Validates that all environment variables are configured correctly.

### Usage

```bash
npm run verify-setup
```

### What It Checks

- All required environment variables present
- GitHub OAuth app credentials valid
- GitHub token has required scopes
- Gemini API key is valid
- R2 bucket is accessible
- JWT_SECRET is properly formatted

---

## Test Gemini Script

Tests the Gemini API integration with a sample image.

### Usage

```bash
npm run test:gemini
```

Requires a test image at `test-samples/sample.jpg` or similar.

### Output

Shows:

- API response time
- Number of bounding boxes detected
- Devanagari text extraction (if present)
- Confidence scores
- Content type detection

---

## Development Scripts

Run from project root:

```bash
# Start dev server
npm run dev

# Build for production
npm run build

# Run tests
npm run test

# Run tests with coverage
npm run test:coverage

# Lint and check code
npm run lint

# Auto-format code
npm run format

# Full validation (lint + check + test + build)
npm run validate
```

---

## CI/CD Integration

For GitHub Actions or other CI systems:

```yaml
# Example GitHub Actions workflow
- name: Setup Environment
  run: npm run bootstrap -- --ci
  env:
    GITHUB_CLIENT_ID: ${{ secrets.GITHUB_CLIENT_ID }}
    GITHUB_CLIENT_SECRET: ${{ secrets.GITHUB_CLIENT_SECRET }}
    GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
    GOOGLE_AI_API_KEY: ${{ secrets.GOOGLE_AI_API_KEY }}
    R2_ACCESS_KEY_ID: ${{ secrets.R2_ACCESS_KEY_ID }}
    R2_SECRET_ACCESS_KEY: ${{ secrets.R2_SECRET_ACCESS_KEY }}
    R2_ACCOUNT_ID: ${{ secrets.R2_ACCOUNT_ID }}

- name: Run Tests
  run: npm run test

- name: Build
  run: npm run build
```

---

## See Also

- [Setup Documentation](../docs/use-cases.md#uc-1-environment-setup--validation)
- [Environment Variables](.env.example)
- [Data Schemas](../docs/data-schemas.md)
