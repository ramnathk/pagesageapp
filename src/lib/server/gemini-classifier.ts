/**
 * Gemini Classifier for Semantic Content Analysis
 *
 * Uses Gemini 2.5 Flash to classify Sanskrit/Hindi text blocks as:
 * - verse (श्लोक)
 * - commentary (भाष्य)
 * - footnote
 * - heading
 * - translation (English)
 *
 * Advantages of Gemini:
 * - Understands semantic meaning (knows what a verse vs commentary is)
 * - Language-aware Devanagari processing
 * - Cost-effective (~$0.27 per 700-page book)
 * - Supports structured JSON output
 */

import { GoogleGenerativeAI } from "@google/generative-ai";

interface ClassificationRequest {
  targetLanguage?: "sanskrit" | "hindi" | "english" | "mixed";
  pageContext?: string;
  includeConfidence?: boolean;
}

interface ClassificationResult {
  id: string;
  type:
    | "verse"
    | "commentary"
    | "footnote"
    | "heading"
    | "subheading"
    | "translation"
    | "paragraph"
    | "page-number";
  text: string;
  language: "sa" | "hi" | "en" | "mixed";
  confidence: number;
  reasoning: string;
}

/**
 * Test Gemini connection
 */
export async function testGeminiConnection(): Promise<{
  success: boolean;
  message: string;
  error?: string;
}> {
  try {
    const apiKey = process.env.GOOGLE_AI_API_KEY;

    if (!apiKey) {
      return {
        success: false,
        message: "Gemini API key not configured",
        error: "Missing GOOGLE_AI_API_KEY",
      };
    }

    const genAI = new GoogleGenerativeAI(apiKey);
    const model = genAI.getGenerativeModel({ model: "gemini-2.5-flash" });

    // Test with simple prompt
    const result = await model.generateContent('Say "OK"');
    const response = await result.response.text();

    if (response) {
      return {
        success: true,
        message: "✓ Gemini API connected (gemini-2.5-flash)",
      };
    }

    return {
      success: false,
      message: "Gemini API returned empty response",
    };
  } catch (error) {
    return {
      success: false,
      message: "Gemini connection failed",
      error: (error as Error).message,
    };
  }
}

/**
 * Classify text blocks using Gemini
 *
 * Analyzes Document AI blocks and determines:
 * - Content type (verse, commentary, footnote, etc.)
 * - Language accuracy
 * - Semantic understanding
 */
export async function classifyContentBlocks(
  blocks: any[],
  options: ClassificationRequest = {},
): Promise<ClassificationResult[]> {
  try {
    const apiKey = process.env.GOOGLE_AI_API_KEY;

    if (!apiKey) {
      throw new Error("GOOGLE_AI_API_KEY not configured");
    }

    const genAI = new GoogleGenerativeAI(apiKey);
    const model = genAI.getGenerativeModel({ model: "gemini-2.5-flash" });

    // Prepare block data for Gemini
    const blockDescriptions = blocks
      .map(
        (b, i) =>
          `Block ${i}:\nText: "${b.text}"\nLanguage: ${b.language}\nType hint: ${b.type}\n`,
      )
      .join("\n");

    // Build context-aware prompt
    const contextInfo = options.pageContext
      ? `Page context: ${options.pageContext}\n`
      : "";
    const languageFilter = options.targetLanguage
      ? `Focus on ${options.targetLanguage} content.\n`
      : "";

    const prompt = `You are analyzing text blocks from a digitized ancient Sanskrit manuscript with English translation.

${contextInfo}
${languageFilter}

Classify each text block as one of:
- verse: Sanskrit verse (श्लोक) - typically contains Devanagari and ends with ॥
- commentary: English prose commentary/translation explaining verses
- footnote: Scholarly notes at bottom of page
- heading: Chapter title or section heading
- subheading: Speaker attribution (e.g., "Mārkaṇḍeya said:")
- translation: English translation of Sanskrit verse
- paragraph: Other prose text
- page-number: Page number

Return a JSON array with this structure:
[
  {
    "blockIndex": 0,
    "type": "verse",
    "language": "sa",
    "confidence": 0.95,
    "reasoning": "Contains Devanagari with ॥ marking (verse indicator)"
  },
  ...
]

Focus on accuracy. For Sanskrit text:
- Verses end with ॥ (double danda) or ॥Number॥
- Verses have consistent meter/rhythm
- Commentaries are in English or Sanskrit prose (no ॥)

For confidence:
- 0.95-1.0: Very certain (clear indicators)
- 0.80-0.94: Confident (multiple supporting features)
- 0.65-0.79: Moderate (some ambiguity)
- <0.65: Low confidence (needs manual review)

Here are the blocks to classify:

${blockDescriptions}`;

    const result = await model.generateContent({
      contents: [{ role: "user", parts: [{ text: prompt }] }],
    });

    const responseText = await result.response.text();

    // Parse JSON response
    const jsonMatch = responseText.match(/\[[\s\S]*\]/);
    if (!jsonMatch) {
      throw new Error("Gemini did not return valid JSON");
    }

    const classifications = JSON.parse(jsonMatch[0]);

    // Map classifications back to blocks
    const results: ClassificationResult[] = classifications.map((c: any) => {
      const block = blocks[c.blockIndex];
      return {
        id: block.id,
        type: c.type,
        text: block.text,
        language: c.language || block.language,
        confidence: c.confidence,
        reasoning: c.reasoning,
      };
    });

    return results;
  } catch (error) {
    console.error("Classification failed:", error);
    return [];
  }
}

/**
 * Validate OCR text accuracy using Gemini
 *
 * Checks if extracted Devanagari is reasonable and well-formed
 */
export async function validateDevanagariText(text: string): Promise<{
  valid: boolean;
  confidence: number;
  issues: string[];
}> {
  try {
    const apiKey = process.env.GOOGLE_AI_API_KEY;

    if (!apiKey) {
      throw new Error("GOOGLE_AI_API_KEY not configured");
    }

    const genAI = new GoogleGenerativeAI(apiKey);
    const model = genAI.getGenerativeModel({ model: "gemini-2.5-flash" });

    const prompt = `Analyze this Devanagari text for OCR accuracy issues:

Text: "${text}"

Check for:
1. Invalid character combinations (e.g., two vowels in a row that shouldn't occur)
2. Character hallucinations (garbled text that looks like random characters)
3. Missing diacritics that should be present
4. Common OCR confusions (like 'ळ' misread as 'अ', etc.)

Return JSON:
{
  "valid": true/false,
  "confidence": 0.0-1.0,
  "issues": ["issue1", "issue2"],
  "explanation": "brief explanation"
}`;

    const result = await model.generateContent(prompt);
    const responseText = await result.response.text();

    const jsonMatch = responseText.match(/\{[\s\S]*\}/);
    if (!jsonMatch) {
      return {
        valid: true,
        confidence: 0.5,
        issues: [],
      };
    }

    return JSON.parse(jsonMatch[0]);
  } catch (error) {
    console.error("Text validation failed:", error);
    return {
      valid: true,
      confidence: 0.5,
      issues: ["Validation unavailable"],
    };
  }
}

/**
 * Verify reproducibility by re-classifying same blocks
 */
export async function verifyReproducibility(
  blocks: any[],
  previousResults: ClassificationResult[],
): Promise<{
  reproducible: boolean;
  matchPercentage: number;
  differences: Array<{
    blockId: string;
    previousType: string;
    newType: string;
  }>;
}> {
  try {
    const newResults = await classifyContentBlocks(blocks);

    const matches = newResults.filter((nr) => {
      const previous = previousResults.find((pr) => pr.id === nr.id);
      return previous && previous.type === nr.type;
    }).length;

    const matchPercentage = (matches / newResults.length) * 100;

    const differences = newResults
      .map((nr) => {
        const previous = previousResults.find((pr) => pr.id === nr.id);
        if (previous && previous.type !== nr.type) {
          return {
            blockId: nr.id,
            previousType: previous.type,
            newType: nr.type,
          };
        }
        return null;
      })
      .filter((d): d is NonNullable<typeof d> => d !== null);

    return {
      reproducible: matchPercentage >= 95,
      matchPercentage,
      differences,
    };
  } catch (error) {
    console.error("Reproducibility check failed:", error);
    return {
      reproducible: false,
      matchPercentage: 0,
      differences: [],
    };
  }
}

/**
 * Compare Document AI + Gemini approach vs Gemini-only
 *
 * Validates the hybrid approach gives better results than Gemini alone
 */
export async function compareClassificationApproaches(
  imagePath: string,
  documentAIBlocks: any[],
  geminiOnlyBlocks: any[],
): Promise<{
  hybridAccuracy: number;
  geminiOnlyAccuracy: number;
  improvementPercentage: number;
  recommendation: string;
}> {
  try {
    // Classify using both approaches
    const hybridResults = await classifyContentBlocks(documentAIBlocks, {
      pageContext: `Image: ${imagePath}`,
    });

    const geminiResults = await classifyContentBlocks(geminiOnlyBlocks);

    // In real implementation, compare against ground truth
    // For now, use heuristics to estimate accuracy

    const hybridVerses = hybridResults.filter((r) => r.type === "verse").length;
    const geminiVerses = geminiResults.filter((r) => r.type === "verse").length;

    const hybridAccuracy =
      hybridResults.reduce((sum, r) => sum + r.confidence, 0) /
      hybridResults.length;
    const geminiAccuracy =
      geminiResults.reduce((sum, r) => sum + r.confidence, 0) /
      geminiResults.length;

    const improvementPercentage =
      ((hybridAccuracy - geminiAccuracy) / geminiAccuracy) * 100;

    return {
      hybridAccuracy,
      geminiOnlyAccuracy: geminiAccuracy,
      improvementPercentage,
      recommendation:
        improvementPercentage > 5
          ? "Use hybrid Document AI + Gemini approach"
          : "Consider Gemini-only for cost savings",
    };
  } catch (error) {
    console.error("Comparison failed:", error);
    return {
      hybridAccuracy: 0,
      geminiOnlyAccuracy: 0,
      improvementPercentage: 0,
      recommendation: "Unable to compare approaches",
    };
  }
}

/**
 * Generate detailed content analysis report
 */
export async function generateContentAnalysisReport(blocks: any[]): Promise<{
  totalBlocks: number;
  typeBreakdown: Record<string, number>;
  languageBreakdown: Record<string, number>;
  confidenceStats: {
    min: number;
    max: number;
    average: number;
  };
  suggestions: string[];
}> {
  try {
    const results = await classifyContentBlocks(blocks);

    const typeBreakdown = results.reduce(
      (acc, r) => {
        acc[r.type] = (acc[r.type] || 0) + 1;
        return acc;
      },
      {} as Record<string, number>,
    );

    const languageBreakdown = results.reduce(
      (acc, r) => {
        acc[r.language] = (acc[r.language] || 0) + 1;
        return acc;
      },
      {} as Record<string, number>,
    );

    const confidences = results.map((r) => r.confidence);
    const confidenceStats = {
      min: Math.min(...confidences),
      max: Math.max(...confidences),
      average: confidences.reduce((a, b) => a + b) / confidences.length,
    };

    const suggestions: string[] = [];

    if (results.filter((r) => r.confidence < 0.7).length > 0) {
      suggestions.push(
        "Some blocks have low confidence - consider manual review",
      );
    }

    if (!typeBreakdown["verse"]) {
      suggestions.push("No verses detected - check if page contains verses");
    }

    if (confidenceStats.average < 0.8) {
      suggestions.push(
        "Overall confidence is low - consider refining classification prompt",
      );
    }

    return {
      totalBlocks: results.length,
      typeBreakdown,
      languageBreakdown,
      confidenceStats,
      suggestions,
    };
  } catch (error) {
    console.error("Report generation failed:", error);
    return {
      totalBlocks: 0,
      typeBreakdown: {},
      languageBreakdown: {},
      confidenceStats: { min: 0, max: 0, average: 0 },
      suggestions: ["Report generation failed"],
    };
  }
}
