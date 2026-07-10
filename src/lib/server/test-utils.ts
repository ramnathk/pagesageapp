/**
 * UC-1 Test Utilities
 *
 * Helper functions for validating environment setup and API connectivity
 */

interface EnvValidationResult {
  valid: boolean;
  missing: string[];
  invalid: string[];
  warnings: string[];
}

/**
 * Validate all required environment variables for UC-1
 */
export function validateEnvironmentVariables(): EnvValidationResult {
  const required = [
    // Google Cloud / Document AI
    "GOOGLE_DOCUMENT_AI_PROJECT_ID",
    "GOOGLE_DOCUMENT_AI_PROCESSOR_ID",
    "GOOGLE_AI_API_KEY",

    // Cloudflare R2
    "R2_ACCESS_KEY_ID",
    "R2_SECRET_ACCESS_KEY",
    "R2_BUCKET_NAME",
    "R2_ACCOUNT_ID",

    // GitHub
    "GITHUB_TOKEN",

    // Session
    "JWT_SECRET",
  ];

  const optional = ["GITHUB_ORG", "GOOGLE_CLOUD_CREDENTIALS"];

  const missing: string[] = [];
  const invalid: string[] = [];
  const warnings: string[] = [];

  // Check required variables
  for (const varName of required) {
    if (!process.env[varName]) {
      missing.push(varName);
    } else if (process.env[varName]?.trim() === "") {
      invalid.push(`${varName} is empty`);
    }
  }

  // Validate formats
  if (process.env.GOOGLE_DOCUMENT_AI_PROCESSOR_ID) {
    if (!process.env.GOOGLE_DOCUMENT_AI_PROCESSOR_ID.includes("projects/")) {
      invalid.push(
        "GOOGLE_DOCUMENT_AI_PROCESSOR_ID format invalid (should be: projects/{id}/locations/{loc}/processors/{id})",
      );
    }
  }

  if (process.env.GITHUB_TOKEN) {
    if (
      !process.env.GITHUB_TOKEN.startsWith("ghp_") &&
      !process.env.GITHUB_TOKEN.startsWith("github_pat_")
    ) {
      warnings.push(
        "GITHUB_TOKEN format unusual (expected to start with ghp_ or github_pat_)",
      );
    }
  }

  if (process.env.GOOGLE_AI_API_KEY) {
    if (!process.env.GOOGLE_AI_API_KEY.startsWith("AIza")) {
      warnings.push(
        "GOOGLE_AI_API_KEY format unusual (expected to start with AIza)",
      );
    }
  }

  // Check optional variables
  for (const varName of optional) {
    if (!process.env[varName]) {
      warnings.push(`${varName} not set (optional)`);
    }
  }

  return {
    valid: missing.length === 0 && invalid.length === 0,
    missing,
    invalid,
    warnings,
  };
}

/**
 * Format validation result for display
 */
export function formatValidationResult(result: EnvValidationResult): string {
  const lines: string[] = [];

  if (result.valid) {
    lines.push("✓ All environment variables validated");
    return lines.join("\n");
  }

  if (result.missing.length > 0) {
    lines.push("✗ Missing required variables:");
    result.missing.forEach((m) => lines.push(`  - ${m}`));
  }

  if (result.invalid.length > 0) {
    lines.push("✗ Invalid variables:");
    result.invalid.forEach((i) => lines.push(`  - ${i}`));
  }

  if (result.warnings.length > 0) {
    lines.push("⚠ Warnings:");
    result.warnings.forEach((w) => lines.push(`  - ${w}`));
  }

  return lines.join("\n");
}

/**
 * Test document structure
 */
export interface TestResult {
  passed: number;
  failed: number;
  skipped: number;
  details: TestDetail[];
}

export interface TestDetail {
  name: string;
  status: "pass" | "fail" | "skip";
  message?: string;
  duration?: number;
}

/**
 * Validate bounding box structure
 */
export function validateBoundingBox(box: any): {
  valid: boolean;
  errors: string[];
} {
  const errors: string[] = [];

  if (typeof box.x !== "number") errors.push("x must be a number");
  if (typeof box.y !== "number") errors.push("y must be a number");
  if (typeof box.width !== "number") errors.push("width must be a number");
  if (typeof box.height !== "number") errors.push("height must be a number");

  if (box.x < 0) errors.push("x cannot be negative");
  if (box.y < 0) errors.push("y cannot be negative");
  if (box.width <= 0) errors.push("width must be positive");
  if (box.height <= 0) errors.push("height must be positive");

  return {
    valid: errors.length === 0,
    errors,
  };
}

/**
 * Validate block structure
 */
export function validateBlock(block: any): {
  valid: boolean;
  errors: string[];
} {
  const errors: string[] = [];

  if (!block.id) errors.push("Missing id");
  if (!block.type) errors.push("Missing type");
  if (!block.text) errors.push("Missing text");
  if (!block.boundingBox) errors.push("Missing boundingBox");
  if (!block.language) errors.push("Missing language");

  if (block.boundingBox) {
    const boxValidation = validateBoundingBox(block.boundingBox);
    if (!boxValidation.valid) {
      errors.push(...boxValidation.errors);
    }
  }

  const validTypes = [
    "verse",
    "commentary",
    "footnote",
    "heading",
    "subheading",
    "paragraph",
    "page-number",
  ];
  if (block.type && !validTypes.includes(block.type)) {
    errors.push(`Invalid type: ${block.type}`);
  }

  const validLanguages = ["sa", "hi", "en", "mixed"];
  if (block.language && !validLanguages.includes(block.language)) {
    errors.push(`Invalid language: ${block.language}`);
  }

  if (typeof block.confidence !== "number") {
    errors.push("confidence must be a number");
  } else if (block.confidence < 0 || block.confidence > 1) {
    errors.push("confidence must be between 0 and 1");
  }

  return {
    valid: errors.length === 0,
    errors,
  };
}

/**
 * Compare two block arrays for reproducibility
 */
export function compareBlocks(
  blocks1: any[],
  blocks2: any[],
): {
  identical: boolean;
  matchPercentage: number;
  differences: Array<{
    index: number;
    field: string;
    value1: any;
    value2: any;
  }>;
} {
  const differences: Array<{
    index: number;
    field: string;
    value1: any;
    value2: any;
  }> = [];

  if (blocks1.length !== blocks2.length) {
    differences.push({
      index: -1,
      field: "length",
      value1: blocks1.length,
      value2: blocks2.length,
    });
  }

  const minLength = Math.min(blocks1.length, blocks2.length);

  for (let i = 0; i < minLength; i++) {
    const b1 = blocks1[i];
    const b2 = blocks2[i];

    // Compare key fields
    const fieldsToCompare = ["id", "type", "text", "language"];

    for (const field of fieldsToCompare) {
      if (b1[field] !== b2[field]) {
        differences.push({
          index: i,
          field,
          value1: b1[field],
          value2: b2[field],
        });
      }
    }

    // Compare bounding boxes with tolerance
    if (b1.boundingBox && b2.boundingBox) {
      const tolerance = 1; // 1px tolerance
      const boxFields = ["x", "y", "width", "height"];

      for (const field of boxFields) {
        if (
          Math.abs(b1.boundingBox[field] - b2.boundingBox[field]) > tolerance
        ) {
          differences.push({
            index: i,
            field: `boundingBox.${field}`,
            value1: b1.boundingBox[field],
            value2: b2.boundingBox[field],
          });
        }
      }
    }
  }

  const matchPercentage =
    minLength > 0 ? ((minLength - differences.length) / minLength) * 100 : 0;

  return {
    identical: differences.length === 0,
    matchPercentage,
    differences,
  };
}

/**
 * Extract Devanagari characters from text
 */
export function extractDevanagari(text: string): string {
  return text.match(/[\u0900-\u097F]+/g)?.join("") || "";
}

/**
 * Check if text contains valid Devanagari
 */
export function hasValidDevanagari(text: string): {
  valid: boolean;
  devanagariCount: number;
  issues: string[];
} {
  const issues: string[] = [];
  const devanagariChars = text.match(/[\u0900-\u097F]/g) || [];
  const devanagariCount = devanagariChars.length;

  if (devanagariCount === 0) {
    return {
      valid: false,
      devanagariCount: 0,
      issues: ["No Devanagari characters found"],
    };
  }

  // Check for common OCR errors in Devanagari
  // Invalid: two consecutive vowels (except specific cases)
  const invalidVowelCombos = /[अ-ऋ][अ-ऋ]/g;
  if (invalidVowelCombos.test(text)) {
    issues.push("Suspicious vowel combinations detected");
  }

  // Check for incomplete characters (combining marks without base)
  const orphanMarks = /[\u093F\u094B\u094C][^a-zA-Z\u0900-\u097F]/g;
  if (orphanMarks.test(text)) {
    issues.push("Found orphaned diacritical marks");
  }

  return {
    valid: issues.length === 0,
    devanagariCount,
    issues,
  };
}

/**
 * Compare confidence scores between runs
 */
export function compareConfidence(
  scores1: number[],
  scores2: number[],
): {
  consistent: boolean;
  averageDifference: number;
  maxDifference: number;
} {
  const minLength = Math.min(scores1.length, scores2.length);
  const differences = [];

  for (let i = 0; i < minLength; i++) {
    differences.push(Math.abs(scores1[i] - scores2[i]));
  }

  const averageDifference =
    differences.length > 0
      ? differences.reduce((a, b) => a + b) / differences.length
      : 0;
  const maxDifference = Math.max(...differences);

  return {
    consistent: maxDifference < 0.1, // Max 10% variance
    averageDifference,
    maxDifference,
  };
}

/**
 * Generate test report
 */
export function generateTestReport(results: TestResult[]): string {
  const lines: string[] = [];
  let totalPassed = 0;
  let totalFailed = 0;
  let totalSkipped = 0;

  lines.push("═══════════════════════════════════════");
  lines.push("UC-1 Setup Verification Report");
  lines.push("═══════════════════════════════════════\n");

  for (const result of results) {
    totalPassed += result.passed;
    totalFailed += result.failed;
    totalSkipped += result.skipped;

    const status = result.failed === 0 ? "✓" : "✗";
    lines.push(`${status} ${result.details[0]?.name || "Test"}`);
    lines.push(
      `  Passed: ${result.passed}, Failed: ${result.failed}, Skipped: ${result.skipped}`,
    );

    const failedTests = result.details.filter((d) => d.status === "fail");
    if (failedTests.length > 0) {
      failedTests.forEach((t) => {
        lines.push(`    ✗ ${t.name}: ${t.message}`);
      });
    }
  }

  lines.push("\n═══════════════════════════════════════");
  lines.push(
    `Total: ${totalPassed} passed, ${totalFailed} failed, ${totalSkipped} skipped`,
  );
  lines.push("═══════════════════════════════════════");

  return lines.join("\n");
}
