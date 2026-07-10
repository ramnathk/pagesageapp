/**
 * Core TypeScript types for the annotation system
 * Defines data structures for blocks, geometry, lineage, and metadata
 */

// Normalized coordinate system (0-1000 scale, device-independent)
export interface BlockGeometry {
  x: number; // 0-1000
  y: number; // 0-1000
  width: number; // 0-1000
  height: number; // 0-1000
  rotation: number; // 0-360 degrees
}

// Semantic roles for text blocks
export enum BlockRole {
  VERSE = "verse",
  COMMENTARY = "commentary",
  GLOSSARY_NOTE = "glossary_note",
  MARGIN_TEXT = "margin_text",
  TRANSLATION = "translation",
  TRANSLITERATION = "transliteration",
  FOOTNOTE = "footnote",
  HEADING = "heading",
  PAGE_NUMBER = "page_number",
  ILLUSTRATION = "illustration",
  TABLE = "table",
  OTHER = "other",
}

// Supported languages
export enum Language {
  SANSKRIT = "sanskrit",
  HINDI = "hindi",
  ENGLISH = "english",
  IAST = "iast", // IAST transliteration
}

// Actor types for lineage tracking
export enum ActorType {
  AI_OCR = "ai_ocr",
  AI_LAYOUT = "ai_layout",
  USER = "user",
  SYSTEM = "system",
}

// Actions recorded in lineage
export enum Action {
  CREATE = "create",
  UPDATE_GEOMETRY = "update_geometry",
  UPDATE_TEXT = "update_text",
  UPDATE_ROLE = "update_role",
  UPDATE_LANGUAGE = "update_language",
  UPDATE_CONFIDENCE = "update_confidence",
  SPLIT = "split",
  MERGE = "merge",
  DELETE = "delete",
  RESTORE = "restore",
}

// Inline reference within block text (footnote, citation, etc.)
export interface InlineReference {
  startOffset: number; // Character offset in text
  endOffset: number;
  type: "footnote" | "citation" | "link";
  targetBlockId?: string; // Reference to another block
  externalUrl?: string;
}

// Block content and semantic metadata
export interface BlockContent {
  text: string;
  role: BlockRole;
  language: Language;
  confidence: number; // 0.0-1.0
  metadata: {
    fontFamily?: string;
    fontSize?: number;
    isBold?: boolean;
    isItalic?: boolean;
    textColor?: string;
    backgroundColor?: string;
  };
  references?: InlineReference[];
}

// Single lineage entry (audit trail)
export interface LineageEntry {
  timestamp: string; // ISO 8601
  actor: {
    type: ActorType;
    id: string; // GitHub username, 'ai_ocr', 'system', etc.
  };
  action: Action;
  details: {
    before?: unknown; // Previous value
    after?: unknown; // New value
    description?: string; // Human-readable summary
  };
}

// Main annotation block combining geometry, content, and history
export interface AnnotationBlock {
  id: string; // UUID
  pageIndex: number;
  geometry: BlockGeometry;
  content: BlockContent;
  lineage: LineageEntry[];
  createdAt: string; // ISO 8601
  updatedAt: string; // ISO 8601
}

// Page state
export interface AnnotationPage {
  id: string; // UUID
  projectId: string;
  pageIndex: number;
  imageUrl: string; // R2 URL or data URI
  imageWidth: number; // Pixel dimensions
  imageHeight: number;
  blocks: AnnotationBlock[];
  createdAt: string; // ISO 8601
  updatedAt: string;
  r2Key?: string; // Cloudflare R2 object key
}

// Save request payload
export interface SavePageRequest {
  pageIndex: number;
  blocks: AnnotationBlock[];
  actorId: string;
  actorType: ActorType;
}

// Response from save operation
export interface SavePageResponse {
  success: boolean;
  pageId: string;
  updatedAt: string;
  commitHash?: string; // Git commit if version control
  error?: string;
}

// Undo/redo state
export interface UndoRedoState {
  blocks: AnnotationBlock[];
  timestamp: string;
  description: string;
}
