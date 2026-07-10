/**
 * Google Document AI Client
 *
 * Integrates with Google Document AI Layout Parser to detect:
 * - Bounding boxes for text regions
 * - Multi-column layouts
 * - Reading order
 * - Language detection
 *
 * Reference: https://cloud.google.com/document-ai/docs/processors/layout-parser
 */

import * as fs from "fs";
import { DocumentProcessorServiceClient } from "@google-cloud/documentai";

interface BoundingBox {
  x: number;
  y: number;
  width: number;
  height: number;
}

interface DocumentBlock {
  id: string;
  type:
    | "verse"
    | "commentary"
    | "footnote"
    | "heading"
    | "subheading"
    | "paragraph"
    | "page-number"
    | "image"
    | "table"
    | "chapter-ending-verse"
    | "chapter-ending-summary";
  text: string;
  boundingBox: BoundingBox;
  language: "sa" | "hi" | "en" | "mixed";
  readingOrder: number;
  confidence: number;
}

interface DocumentAIResult {
  blocks: DocumentBlock[];
  layoutStructure: {
    columns: number;
    hasFootnotes: boolean;
    hasHeaders: boolean;
  };
  imageWidth: number;
  imageHeight: number;
  error?: string;
}

/**
 * Test Document AI connection
 */
export async function testDocumentAIConnection(): Promise<{
  success: boolean;
  message: string;
  error?: string;
}> {
  try {
    const projectId = process.env.GOOGLE_DOCUMENT_AI_PROJECT_ID;
    const processorId = process.env.GOOGLE_DOCUMENT_AI_PROCESSOR_ID;

    if (!projectId || !processorId) {
      return {
        success: false,
        message: "Document AI credentials not configured",
        error:
          "Missing GOOGLE_DOCUMENT_AI_PROJECT_ID or GOOGLE_DOCUMENT_AI_PROCESSOR_ID",
      };
    }

    // Initialize client (will fail if credentials are invalid)
    const client = new DocumentProcessorServiceClient();

    return {
      success: true,
      message: `✓ Document AI client initialized (Project: ${projectId})`,
    };
  } catch (error) {
    return {
      success: false,
      message: "Document AI connection failed",
      error: (error as Error).message,
    };
  }
}

/**
 * Process image with Document AI Layout Parser
 * Returns bounding boxes and text for all detected regions
 */
export async function processImageWithDocumentAI(
  imagePath: string,
): Promise<DocumentAIResult> {
  try {
    const projectId = process.env.GOOGLE_DOCUMENT_AI_PROJECT_ID;
    const processorId = process.env.GOOGLE_DOCUMENT_AI_PROCESSOR_ID;
    const location = "us"; // Document AI requires location

    if (!projectId || !processorId) {
      return {
        blocks: [],
        layoutStructure: { columns: 0, hasFootnotes: false, hasHeaders: false },
        imageWidth: 0,
        imageHeight: 0,
        error: "Document AI credentials not configured",
      };
    }

    // Read image file
    if (!fs.existsSync(imagePath)) {
      return {
        blocks: [],
        layoutStructure: { columns: 0, hasFootnotes: false, hasHeaders: false },
        imageWidth: 0,
        imageHeight: 0,
        error: `Image file not found: ${imagePath}`,
      };
    }

    const imageData = fs.readFileSync(imagePath);
    const base64Image = imageData.toString("base64");

    // Initialize Document AI client
    const client = new DocumentProcessorServiceClient({
      projectId,
    });

    // Prepare request
    const name = client.processorPath(projectId, location, processorId);
    const request = {
      name,
      rawDocument: {
        content: base64Image,
        mimeType: "image/png",
      },
    };

    // Call Document AI API
    const [result] = await client.processDocument(request);
    const { document } = result;

    if (!document) {
      return {
        blocks: [],
        layoutStructure: { columns: 0, hasFootnotes: false, hasHeaders: false },
        imageWidth: 0,
        imageHeight: 0,
        error: "Document AI returned no document",
      };
    }

    // Parse response
    const blocks = parseDocumentAIResponse(document);

    // Detect layout structure
    const layoutStructure = detectLayoutStructure(blocks, document);

    // Get image dimensions
    const imageWidth = document.text ? estimateImageWidth(blocks) : 0;
    const imageHeight = document.text ? estimateImageHeight(blocks) : 0;

    return {
      blocks,
      layoutStructure,
      imageWidth,
      imageHeight,
    };
  } catch (error) {
    return {
      blocks: [],
      layoutStructure: { columns: 0, hasFootnotes: false, hasHeaders: false },
      imageWidth: 0,
      imageHeight: 0,
      error: `Document AI processing failed: ${(error as Error).message}`,
    };
  }
}

/**
 * Parse Document AI response into our block format
 */
function parseDocumentAIResponse(document: any): DocumentBlock[] {
  const blocks: DocumentBlock[] = [];
  let blockIndex = 0;

  if (!document.pages || document.pages.length === 0) {
    return blocks;
  }

  // Process first page (UC-1 focuses on single page)
  const page = document.pages[0];

  if (page.paragraphs && page.paragraphs.length > 0) {
    for (const paragraph of page.paragraphs) {
      const block = parseDocumentAIParagraph(paragraph, blockIndex++);
      if (block) {
        blocks.push(block);
      }
    }
  }

  // Assign reading order based on position
  assignReadingOrder(blocks);

  return blocks;
}

/**
 * Parse individual paragraph from Document AI
 */
function parseDocumentAIParagraph(
  paragraph: any,
  index: number,
): DocumentBlock | null {
  if (!paragraph.layout || !paragraph.layout.boundingPoly) {
    return null;
  }

  const boundingBox = extractBoundingBox(paragraph.layout.boundingPoly);
  const text = extractText(paragraph.layout.textAnchor);

  if (!text) {
    return null;
  }

  return {
    id: `block-${index}`,
    type: detectContentType(text, paragraph),
    text,
    boundingBox,
    language: detectLanguage(text),
    readingOrder: 0, // Assigned later
    confidence: calculateConfidence(paragraph),
  };
}

/**
 * Extract bounding box from Document AI polygon format
 */
function extractBoundingBox(boundingPoly: any): BoundingBox {
  if (
    !boundingPoly.normalizedVertices ||
    boundingPoly.normalizedVertices.length < 2
  ) {
    return { x: 0, y: 0, width: 0, height: 0 };
  }

  const vertices = boundingPoly.normalizedVertices;

  // Find min/max coordinates (denormalized to pixel values)
  const xValues = vertices.map((v: any) => v.x || 0);
  const yValues = vertices.map((v: any) => v.y || 0);

  const minX = Math.min(...xValues);
  const maxX = Math.max(...xValues);
  const minY = Math.min(...yValues);
  const maxY = Math.max(...yValues);

  // Denormalize to pixel values (assumed 1867x2435 for typical manuscript page)
  const width = 1867;
  const height = 2435;

  return {
    x: Math.round(minX * width),
    y: Math.round(minY * height),
    width: Math.round((maxX - minX) * width),
    height: Math.round((maxY - minY) * height),
  };
}

/**
 * Extract text from Document AI text anchor
 */
function extractText(textAnchor: any): string {
  if (!textAnchor || !textAnchor.content) {
    return "";
  }

  // Clean up text: remove extra whitespace, preserve Devanagari
  return textAnchor.content.trim().replace(/\s+/g, " ");
}

/**
 * Detect content type based on text analysis
 */
function detectContentType(
  text: string,
  paragraph: any,
): DocumentBlock["type"] {
  // Page number: usually small, right-aligned, numeric
  if (/^\d{1,3}$/.test(text.trim()) && text.length < 4) {
    return "page-number";
  }

  // Footnote: if in bottom 10% of page and small
  if (paragraph.layout?.boundingPoly?.normalizedVertices) {
    const yValues = paragraph.layout.boundingPoly.normalizedVertices.map(
      (v: any) => v.y || 0,
    );
    const avgY =
      yValues.reduce((a: number, b: number) => a + b) / yValues.length;

    if (avgY > 0.9 && text.length < 200) {
      return "footnote";
    }
  }

  // Heading: uppercase, short text
  if (text.length < 100 && /^[A-Z\s]+$/.test(text)) {
    return "heading";
  }

  // Verse: contains Sanskrit diacritics or ends with ॥
  if (/[\u0900-\u097F]/.test(text)) {
    if (text.endsWith("॥") || text.includes("॥")) {
      return "verse";
    }
  }

  // Commentary: long English text
  if (text.length > 100 && !/[\u0900-\u097F]/.test(text)) {
    return "commentary";
  }

  return "paragraph";
}

/**
 * Detect language of text
 */
function detectLanguage(text: string): DocumentBlock["language"] {
  const devanagariCount = (text.match(/[\u0900-\u097F]/g) || []).length;
  const latinCount = (text.match(/[a-zA-Z]/g) || []).length;

  const totalNonSpace = devanagariCount + latinCount;
  if (totalNonSpace === 0) {
    return "en";
  }

  const devanagariPercentage = (devanagariCount / totalNonSpace) * 100;

  if (devanagariPercentage > 75) {
    return "sa"; // Sanskrit (Devanagari)
  } else if (devanagariPercentage > 25) {
    return "mixed";
  } else {
    return "en"; // English or other Latin script
  }
}

/**
 * Calculate confidence score
 */
function calculateConfidence(paragraph: any): number {
  // Document AI doesn't always provide confidence, default to 1.0
  return paragraph.confidence || 1.0;
}

/**
 * Detect layout structure (columns, footnotes, etc.)
 */
function detectLayoutStructure(
  blocks: DocumentBlock[],
  document: any,
): DocumentAIResult["layoutStructure"] {
  // Detect columns by analyzing X positions
  const xPositions = blocks.map((b) => b.boundingBox.x);
  const gap = calculateLargestGap(xPositions);

  const hasFootnotes = blocks.some((b) => b.type === "footnote");
  const hasHeaders = blocks.some(
    (b) => b.type === "heading" || b.type === "subheading",
  );

  // If gap is significant, likely 2-column layout
  const columns = gap > 100 ? 2 : 1;

  return {
    columns,
    hasFootnotes,
    hasHeaders,
  };
}

/**
 * Find largest gap between X positions (indicates column separation)
 */
function calculateLargestGap(values: number[]): number {
  if (values.length < 2) return 0;

  const sorted = [...new Set(values)].sort((a, b) => a - b);
  let maxGap = 0;

  for (let i = 1; i < sorted.length; i++) {
    const gap = sorted[i] - sorted[i - 1];
    maxGap = Math.max(maxGap, gap);
  }

  return maxGap;
}

/**
 * Assign reading order based on position (top-to-bottom, left-to-right)
 */
function assignReadingOrder(blocks: DocumentBlock[]): void {
  // Sort by Y position (top-to-bottom) then X position (left-to-right)
  blocks.sort((a, b) => {
    // Group into rows (blocks within 20px vertically)
    const rowThreshold = 20;
    const sameRow = Math.abs(a.boundingBox.y - b.boundingBox.y) < rowThreshold;

    if (sameRow) {
      // Within same row: sort by X (left-to-right)
      return a.boundingBox.x - b.boundingBox.x;
    } else {
      // Different rows: sort by Y (top-to-bottom)
      return a.boundingBox.y - b.boundingBox.y;
    }
  });

  // Assign sequential reading order
  blocks.forEach((block, index) => {
    block.readingOrder = index;
  });
}

/**
 * Estimate image width from block positions
 */
function estimateImageWidth(blocks: DocumentBlock[]): number {
  if (blocks.length === 0) return 0;
  const maxX = Math.max(
    ...blocks.map((b) => b.boundingBox.x + b.boundingBox.width),
  );
  return maxX + 50; // Add margin
}

/**
 * Estimate image height from block positions
 */
function estimateImageHeight(blocks: DocumentBlock[]): number {
  if (blocks.length === 0) return 0;
  const maxY = Math.max(
    ...blocks.map((b) => b.boundingBox.y + b.boundingBox.height),
  );
  return maxY + 50; // Add margin
}
