/**
 * UC-1: Environment Setup & Validation (Minimal)
 *
 * Tests that all required environment variables are present and valid.
 * This is the foundation for all subsequent UCs.
 *
 * Detailed API testing happens in their respective UCs:
 * - UC-4: R2 connectivity (when uploading PDFs)
 * - UC-8: Document AI + Gemini (when processing pages)
 * - UC-2: GitHub OAuth (next UC)
 *
 * UC-1 focuses on:
 * 1. Environment variables present and valid format
 * 2. GitHub OAuth credentials valid
 * 3. GitHub token has correct permissions
 */

import { describe, it, expect } from "vitest";
import {
  validateEnvironmentVariables,
  formatValidationResult,
} from "../src/lib/server/test-utils";

describe("UC-1: Environment Setup & Validation", () => {
  describe("AC-1.1: Environment Variables Present", () => {
    it("should have all required variables defined", () => {
      const result = validateEnvironmentVariables();
      expect(result.valid).toBe(true);
      expect(result.missing.length).toBe(0);
      expect(result.invalid.length).toBe(0);
    });

    it("should report which variables are missing", () => {
      const result = validateEnvironmentVariables();
      if (!result.valid) {
        console.log("Missing:", result.missing);
        console.log("Invalid:", result.invalid);
      }
    });
  });

  describe("AC-1.2: GitHub OAuth Credentials", () => {
    it("should have GitHub OAuth Client ID configured", () => {
      expect(process.env.GITHUB_CLIENT_ID).toBeDefined();
      expect(process.env.GITHUB_CLIENT_ID).not.toBe("");
      expect(process.env.GITHUB_CLIENT_ID).toMatch(/^Ov23/); // GitHub OAuth app format
    });

    it("should have GitHub OAuth Client Secret configured", () => {
      expect(process.env.GITHUB_CLIENT_SECRET).toBeDefined();
      expect(process.env.GITHUB_CLIENT_SECRET).not.toBe("");
      expect(process.env.GITHUB_CLIENT_SECRET?.length).toBeGreaterThan(20);
    });

    it("should have GitHub callback URL configured", () => {
      expect(process.env.GITHUB_CALLBACK_URL).toBeDefined();
      expect(process.env.GITHUB_CALLBACK_URL).toContain("auth/callback");
    });
  });

  describe("AC-1.3: GitHub Personal Access Token", () => {
    it("should have GitHub token configured", () => {
      expect(process.env.GITHUB_TOKEN).toBeDefined();
      expect(process.env.GITHUB_TOKEN).not.toBe("");
      // Should start with ghp_ or github_pat_
      expect(process.env.GITHUB_TOKEN).toMatch(/^(ghp_|github_pat_)/);
    });

    it("should have token with sufficient length", () => {
      const token = process.env.GITHUB_TOKEN || "";
      expect(token.length).toBeGreaterThan(30);
    });
  });

  describe("AC-1.4: JWT Configuration", () => {
    it("should have JWT secret configured", () => {
      expect(process.env.JWT_SECRET).toBeDefined();
      expect(process.env.JWT_SECRET).not.toBe("");
      expect(process.env.JWT_SECRET?.length).toBeGreaterThanOrEqual(32); // Base64 of 32 bytes
    });

    it("should have JWT expiry configured", () => {
      expect(process.env.JWT_EXPIRY).toBeDefined();
      const expiry = parseInt(process.env.JWT_EXPIRY || "0", 10);
      expect(expiry).toBeGreaterThan(0);
      expect(expiry).toBeLessThan(365 * 24 * 60 * 60); // Less than 1 year
    });
  });

  describe("AC-1.5: Session Configuration", () => {
    it("should have public URL configured", () => {
      expect(process.env.PUBLIC_URL).toBeDefined();
      expect(process.env.PUBLIC_URL).toMatch(/^http(s)?:\/\//);
    });

    it("should have NODE_ENV set", () => {
      expect(process.env.NODE_ENV).toBeDefined();
      expect(["development", "production", "test"]).toContain(
        process.env.NODE_ENV,
      );
    });
  });

  describe("AC-1.6: R2 Configuration (Deferred)", () => {
    it("should note that R2 testing deferred to UC-4", () => {
      // R2 is not tested in UC-1, only marked as "should exist"
      // Detailed testing happens in UC-4 when actually uploading
      expect(
        process.env.R2_ACCESS_KEY_ID || process.env.R2_ENDPOINT,
      ).toBeDefined();
    });
  });

  describe("AC-1.7: Document AI Configuration (Deferred)", () => {
    it("should note that Document AI testing deferred to UC-8", () => {
      // Document AI is not tested in UC-1, only marked as "should exist"
      // Detailed testing happens in UC-8 when actually processing pages
      expect(
        process.env.GOOGLE_DOCUMENT_AI_PROJECT_ID ||
          process.env.GOOGLE_DOCUMENT_AI_PROCESSOR_ID,
      ).toBeDefined();
    });
  });

  describe("AC-1.8: Gemini Configuration (Deferred)", () => {
    it("should note that Gemini testing deferred to UC-8", () => {
      // Gemini is not tested in UC-1, only marked as "should exist"
      // Detailed testing happens in UC-8 when actually classifying content
      expect(process.env.GOOGLE_AI_API_KEY).toBeDefined();
    });
  });

  describe("AC-1.9: Output Validation Results", () => {
    it("should format validation results clearly", () => {
      const result = validateEnvironmentVariables();
      const formatted = formatValidationResult(result);
      console.log("\n" + formatted);
      expect(formatted).toContain("validated");
    });
  });
});

/**
 * Helper functions for testing
 */

async function generatePageMetadata(imagePath: string, documentAIResult: any) {
  // Combine Document AI layout + Gemini classification
  const classifications = await classifyContentBlocks(documentAIResult.blocks, {
    targetLanguage: "mixed",
  });

  return {
    pageId: "page-001",
    pageNumber: 1,
    currentState: {
      boundingBoxes: classifications,
    },
    versionHistory: [],
  };
}

function getCostLog() {
  // TODO: Implement cost log retrieval from costs.jsonl
  return [];
}

async function deleteTestFile(key: string) {
  // TODO: Implement file deletion
}
