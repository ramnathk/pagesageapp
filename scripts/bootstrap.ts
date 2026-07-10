#!/usr/bin/env tsx
/**
 * PageSage Bootstrap Script
 *
 * Automates environment setup for local development and CI/CD pipelines.
 * Requires: gh CLI, gcloud CLI, Node.js 20+
 *
 * Usage:
 *   npm run bootstrap -- [--production] [--ci]
 *
 * Options:
 *   --production: Set up for production environment
 *   --ci: Non-interactive mode for CI/CD pipelines
 */

import * as fs from "fs";
import * as path from "path";
import { execSync } from "child_process";
import * as crypto from "crypto";
import * as readline from "readline";

const PROJECT_ROOT = path.resolve(__dirname, "..");
const ENV_LOCAL_PATH = path.join(PROJECT_ROOT, ".env.local");
const ENV_EXAMPLE_PATH = path.join(PROJECT_ROOT, ".env.example");

interface BootstrapConfig {
  production: boolean;
  ci: boolean;
  interactive: boolean;
}

interface EnvironmentConfig {
  githubClientId: string;
  githubClientSecret: string;
  githubToken: string;
  googleAiApiKey: string;
  r2AccessKeyId: string;
  r2SecretAccessKey: string;
  r2BucketName: string;
  r2AccountId: string;
  jwtSecret: string;
  publicUrl: string;
}

const config: BootstrapConfig = {
  production: process.argv.includes("--production"),
  ci: process.argv.includes("--ci"),
  interactive: !process.argv.includes("--ci"),
};

const rl = readline.createInterface({
  input: process.stdin,
  output: process.stdout,
});

function log(message: string) {
  console.log(`\n📌 ${message}`);
}

function logSuccess(message: string) {
  console.log(`\n✅ ${message}`);
}

function logError(message: string) {
  console.error(`\n❌ ${message}`);
}

function logStep(number: number, title: string) {
  console.log(`\n${"─".repeat(60)}`);
  console.log(`Step ${number}: ${title}`);
  console.log(`${"─".repeat(60)}`);
}

function question(prompt: string): Promise<string> {
  return new Promise((resolve) => {
    rl.question(prompt, (answer) => {
      resolve(answer.trim());
    });
  });
}

function generateJwtSecret(): string {
  return crypto.randomBytes(32).toString("base64");
}

function checkCliTools(): boolean {
  const tools = ["gh", "gcloud", "node"];
  const missing: string[] = [];

  for (const tool of tools) {
    try {
      execSync(`which ${tool}`, { stdio: "ignore" });
    } catch {
      missing.push(tool);
    }
  }

  if (missing.length > 0) {
    logError(
      `Missing required CLI tools: ${missing.join(", ")}\n\nInstall with:\n` +
        `  - GitHub CLI (gh): https://cli.github.com/\n` +
        `  - Google Cloud CLI (gcloud): https://cloud.google.com/sdk/docs/install\n` +
        `  - Node.js 20+: https://nodejs.org/\n`,
    );
    return false;
  }

  logSuccess("All CLI tools found");
  return true;
}

function checkGhAuthenticated(): boolean {
  try {
    execSync("gh auth status", { stdio: "ignore" });
    logSuccess("GitHub CLI authenticated");
    return true;
  } catch {
    logError(
      "GitHub CLI not authenticated.\n\nRun: gh auth login\n" +
        "Then re-run this bootstrap script.",
    );
    return false;
  }
}

async function createGithubOAuthApp(): Promise<string | null> {
  logStep(1, "GitHub OAuth App Setup");

  if (!config.interactive) {
    log("Skipping GitHub OAuth app creation (non-interactive mode)");
    log("Create manually at: https://github.com/settings/developers");
    return null;
  }

  const appName = await question(
    "GitHub OAuth App name [PageSage Development]: ",
  );
  const homepageUrl = await question("Homepage URL [http://localhost:5173]: ");
  const callbackUrl = await question(
    "Callback URL [http://localhost:5173/auth/callback]: ",
  );

  log("Opening GitHub Developer Settings...");
  log("Please create OAuth app manually with:");
  log(`  Name: ${appName || "PageSage Development"}`);
  log(`  Homepage URL: ${homepageUrl || "http://localhost:5173"}`);
  log(
    `  Callback URL: ${callbackUrl || "http://localhost:5173/auth/callback"}`,
  );

  const clientId = await question("\nEnter Client ID: ");
  const clientSecret = await question("Enter Client Secret: ");

  if (!clientId || !clientSecret) {
    logError("OAuth app credentials not provided");
    return null;
  }

  logSuccess("GitHub OAuth app configured");
  return clientId;
}

async function createGithubPat(): Promise<string | null> {
  logStep(2, "GitHub Personal Access Token");

  if (!config.interactive) {
    log("Skipping GitHub PAT creation (non-interactive mode)");
    log("Create manually at: https://github.com/settings/tokens");
    return null;
  }

  log("GitHub Personal Access Token (classic) required");
  log("Scopes needed: repo (all), user:email");
  log("Create at: https://github.com/settings/tokens");

  const token = await question("Enter GitHub Personal Access Token: ");

  if (!token) {
    logError("GitHub token not provided");
    return null;
  }

  try {
    execSync(`gh auth status --show-token 2>/dev/null`, {
      stdio: "ignore",
      env: { ...process.env, GITHUB_TOKEN: token },
    });
    logSuccess("GitHub token validated");
  } catch {
    log("Warning: Could not validate token format");
  }

  return token;
}

async function setupGoogleCloud(): Promise<{
  projectId: string;
  aiApiKey: string;
} | null> {
  logStep(3, "Google Cloud Setup (Gemini API)");

  if (!config.interactive) {
    log("Skipping Google Cloud setup (non-interactive mode)");
    log("Create manually:");
    log("  1. Go to https://console.cloud.google.com/");
    log('  2. Create new project: "PageSage Development"');
    log("  3. Enable Gemini API (generativelanguage.googleapis.com)");
    log("  4. Get API key from https://aistudio.google.com/app/apikey");
    return null;
  }

  log("Google Cloud project setup");
  const projectId = await question("Enter Google Cloud Project ID: ");

  if (!projectId) {
    logError("Project ID not provided");
    return null;
  }

  log("Getting Gemini API key...");
  const aiApiKey = await question(
    "Enter Gemini API key (from https://aistudio.google.com/app/apikey): ",
  );

  if (!aiApiKey) {
    logError("Gemini API key not provided");
    return null;
  }

  logSuccess("Google Cloud configured");
  return { projectId, aiApiKey };
}

async function setupCloudflareR2(): Promise<{
  r2AccessKeyId: string;
  r2SecretAccessKey: string;
  r2BucketName: string;
  r2AccountId: string;
} | null> {
  logStep(4, "Cloudflare R2 Bucket Setup");

  if (!config.interactive) {
    log("Skipping R2 setup (non-interactive mode)");
    log("Create manually:");
    log("  1. Go to https://dash.cloudflare.com/");
    log("  2. Navigate to R2 Object Storage");
    log("  3. Create bucket: pagesage-storage");
    log("  4. Generate API token with Edit permissions");
    return null;
  }

  log("Cloudflare R2 bucket setup");
  log("Go to https://dash.cloudflare.com/ to set up R2");

  const accessKeyId = await question("Enter R2 Access Key ID: ");
  const secretAccessKey = await question("Enter R2 Secret Access Key: ");
  const bucketName = await question(
    "Enter R2 Bucket Name [pagesage-storage]: ",
  );
  const accountId = await question("Enter Cloudflare Account ID: ");

  if (!accessKeyId || !secretAccessKey || !accountId) {
    logError("R2 credentials incomplete");
    return null;
  }

  logSuccess("Cloudflare R2 configured");
  return {
    r2AccessKeyId: accessKeyId,
    r2SecretAccessKey: secretAccessKey,
    r2BucketName: bucketName || "pagesage-storage",
    r2AccountId: accountId,
  };
}

async function gatherEnvironmentConfig(): Promise<EnvironmentConfig | null> {
  logStep(5, "Gathering Configuration");

  // GitHub OAuth
  const githubClientId = await question("GitHub OAuth Client ID: ");
  const githubClientSecret = await question("GitHub OAuth Client Secret: ");
  const githubToken = await question("GitHub Personal Access Token: ");

  // Google Cloud
  const googleAiApiKey = await question("Gemini API Key: ");

  // Cloudflare R2
  const r2AccessKeyId = await question("R2 Access Key ID: ");
  const r2SecretAccessKey = await question("R2 Secret Access Key: ");
  const r2BucketName = await question("R2 Bucket Name [pagesage-storage]: ");
  const r2AccountId = await question("Cloudflare Account ID: ");

  const jwtSecret = generateJwtSecret();
  const publicUrl = config.production
    ? "https://pagesage.app"
    : "http://localhost:5173";

  if (
    !githubClientId ||
    !githubClientSecret ||
    !githubToken ||
    !googleAiApiKey ||
    !r2AccessKeyId ||
    !r2SecretAccessKey ||
    !r2AccountId
  ) {
    logError("Some required credentials missing");
    return null;
  }

  return {
    githubClientId,
    githubClientSecret,
    githubToken,
    googleAiApiKey,
    r2AccessKeyId,
    r2SecretAccessKey,
    r2BucketName: r2BucketName || "pagesage-storage",
    r2AccountId,
    jwtSecret,
    publicUrl,
  };
}

async function writeEnvFile(config: EnvironmentConfig): Promise<boolean> {
  logStep(6, "Writing .env.local");

  const envContent = `# PageSage Environment Configuration
# Auto-generated by bootstrap script on ${new Date().toISOString()}

# GitHub OAuth
GITHUB_CLIENT_ID=${config.githubClientId}
GITHUB_CLIENT_SECRET=${config.githubClientSecret}
GITHUB_TOKEN=${config.githubToken}
GITHUB_CALLBACK_URL=http://localhost:5173/auth/callback

# Google Cloud (Gemini API)
GOOGLE_AI_API_KEY=${config.googleAiApiKey}

# Cloudflare R2
R2_ACCESS_KEY_ID=${config.r2AccessKeyId}
R2_SECRET_ACCESS_KEY=${config.r2SecretAccessKey}
R2_BUCKET_NAME=${config.r2BucketName}
R2_ACCOUNT_ID=${config.r2AccountId}
R2_ENDPOINT=https://${config.r2AccountId}.r2.cloudflarestorage.com

# Session
JWT_SECRET=${config.jwtSecret}
JWT_EXPIRY=604800

# Application
PUBLIC_URL=${config.publicUrl}
NODE_ENV=${config.production ? "production" : "development"}

# GitHub Organization (optional, for multi-org support)
# GITHUB_ORG=pagesage-books
`;

  try {
    fs.writeFileSync(ENV_LOCAL_PATH, envContent);
    fs.chmodSync(ENV_LOCAL_PATH, 0o600); // Read/write only for owner
    logSuccess(`.env.local created at ${ENV_LOCAL_PATH}`);
    log("⚠️  WARNING: This file contains secrets. Never commit to git!");
    return true;
  } catch (error) {
    logError(`Failed to write .env.local: ${(error as Error).message}`);
    return false;
  }
}

async function validateSetup(): Promise<boolean> {
  logStep(7, "Validating Setup");

  if (!fs.existsSync(ENV_LOCAL_PATH)) {
    logError(".env.local not found");
    return false;
  }

  const envContent = fs.readFileSync(ENV_LOCAL_PATH, "utf-8");
  const requiredVars = [
    "GITHUB_CLIENT_ID",
    "GITHUB_CLIENT_SECRET",
    "GITHUB_TOKEN",
    "GOOGLE_AI_API_KEY",
    "R2_ACCESS_KEY_ID",
    "R2_SECRET_ACCESS_KEY",
    "R2_BUCKET_NAME",
    "R2_ACCOUNT_ID",
    "JWT_SECRET",
  ];

  const missing: string[] = [];
  for (const variable of requiredVars) {
    if (!envContent.includes(`${variable}=`)) {
      missing.push(variable);
    }
  }

  if (missing.length > 0) {
    logError(`Missing environment variables: ${missing.join(", ")}`);
    return false;
  }

  logSuccess("All required environment variables present");

  // Try loading the config to validate syntax
  try {
    require("dotenv").config({ path: ENV_LOCAL_PATH });
    logSuccess("Environment configuration is valid");
    return true;
  } catch (error) {
    logError(`Invalid environment configuration: ${(error as Error).message}`);
    return false;
  }
}

async function main() {
  console.log("\n" + "═".repeat(60));
  console.log("🚀 PageSage Bootstrap Script");
  console.log("═".repeat(60));
  console.log(
    `Environment: ${config.production ? "Production" : "Development"}`,
  );
  console.log(`Mode: ${config.ci ? "CI/CD (non-interactive)" : "Interactive"}`);

  // Check prerequisites
  if (!checkCliTools()) {
    process.exit(1);
  }

  if (!checkGhAuthenticated()) {
    process.exit(1);
  }

  try {
    // Step 1: GitHub OAuth
    const clientId = await createGithubOAuthApp();
    if (!clientId && config.interactive) {
      logError("GitHub OAuth setup failed");
      process.exit(1);
    }

    // Step 2: GitHub PAT
    const token = await createGithubPat();
    if (!token && config.interactive) {
      logError("GitHub token setup failed");
      process.exit(1);
    }

    // Step 3: Google Cloud
    const googleConfig = await setupGoogleCloud();
    if (!googleConfig && config.interactive) {
      logError("Google Cloud setup failed");
      process.exit(1);
    }

    // Step 4: R2
    const r2Config = await setupCloudflareR2();
    if (!r2Config && config.interactive) {
      logError("R2 setup failed");
      process.exit(1);
    }

    // Step 5: Gather all config OR prompt for values if interactive
    let envConfig: EnvironmentConfig | null = null;

    if (clientId && token && googleConfig && r2Config) {
      // Auto mode: we have all values
      envConfig = {
        githubClientId: clientId,
        githubClientSecret: "",
        githubToken: token,
        googleAiApiKey: googleConfig.aiApiKey,
        r2AccessKeyId: r2Config.r2AccessKeyId,
        r2SecretAccessKey: r2Config.r2SecretAccessKey,
        r2BucketName: r2Config.r2BucketName,
        r2AccountId: r2Config.r2AccountId,
        jwtSecret: generateJwtSecret(),
        publicUrl: config.production
          ? "https://pagesage.app"
          : "http://localhost:5173",
      };
    } else if (config.interactive) {
      // Prompt for missing values
      envConfig = await gatherEnvironmentConfig();
    } else {
      logError("Non-interactive mode requires all credentials");
      process.exit(1);
    }

    if (!envConfig) {
      logError("Failed to gather environment configuration");
      process.exit(1);
    }

    // Step 6: Write .env.local
    if (!(await writeEnvFile(envConfig))) {
      process.exit(1);
    }

    // Step 7: Validate
    if (!(await validateSetup())) {
      process.exit(1);
    }

    // Success
    console.log("\n" + "═".repeat(60));
    logSuccess("✨ Bootstrap Complete!");
    console.log("═".repeat(60));

    console.log("\nNext steps:");
    console.log("  1. Verify .env.local settings are correct");
    console.log("  2. Run: npm run verify-setup");
    console.log("  3. Run: npm run dev");
    console.log("\n📚 Documentation:");
    console.log("  - Setup Guide: docs/use-cases.md#uc-1");
    console.log("  - Data Schemas: docs/data-schemas.md");
    console.log(
      "  - Architecture: docs/deployment-architecture-cloudflare-github.md",
    );
  } catch (error) {
    logError(`Bootstrap failed: ${(error as Error).message}`);
    process.exit(1);
  } finally {
    rl.close();
  }
}

// Run bootstrap
main();
