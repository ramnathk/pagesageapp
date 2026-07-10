/**
 * Cloudflare R2 Service
 * Handles secure image serving via presigned URLs
 * Bucket remains private - all access requires signed temporary links
 */

import { S3Client, GetObjectCommand } from "@aws-sdk/client-s3";
import { getSignedUrl } from "@aws-sdk/s3-request-presigner";

const s3Client = new S3Client({
  region: "auto",
  credentials: {
    accessKeyId: process.env.R2_ACCESS_KEY_ID || "",
    secretAccessKey: process.env.R2_SECRET_ACCESS_KEY || "",
  },
  endpoint: process.env.R2_ENDPOINT || "",
});

/**
 * Generate a presigned URL for a page image
 * URL expires in 60 minutes - requires fresh generation on each page load
 * This prevents unauthorized enumeration of bucket contents
 *
 * @param projectId - Project identifier
 * @param pageIndex - Page number (0-indexed)
 * @param expiresIn - Expiration time in seconds (default: 3600 = 60 minutes)
 * @returns Temporary signed URL valid for 60 minutes
 * @throws Error if R2 credentials missing or API call fails
 */
export async function getPresignedImageUrl(
  projectId: string,
  pageIndex: number,
  expiresIn: number = 3600,
): Promise<string> {
  if (!process.env.R2_BUCKET_NAME) {
    throw new Error("R2_BUCKET_NAME environment variable not set");
  }

  // Construct R2 object key (same path used for storage)
  // Format: projects/{projectId}/pages/page-{pageIndex:03d}.png
  const pageNum = String(pageIndex).padStart(3, "0");
  const objectKey = `projects/${projectId}/pages/page-${pageNum}.png`;

  try {
    // Create a GetObject command to generate presigned URL for
    const command = new GetObjectCommand({
      Bucket: process.env.R2_BUCKET_NAME,
      Key: objectKey,
    });

    // Generate presigned URL with specified expiration
    const url = await getSignedUrl(s3Client, command, { expiresIn });

    return url;
  } catch (error) {
    const message = error instanceof Error ? error.message : "Unknown error";
    throw new Error(
      `Failed to generate presigned URL for page ${pageIndex}: ${message}`,
    );
  }
}

/**
 * Get presigned URL for original (unprocessed) PDF
 * Used for download functionality
 *
 * @param projectId - Project identifier
 * @param expiresIn - Expiration time in seconds (default: 3600)
 * @returns Temporary signed URL
 */
export async function getPresignedPdfUrl(
  projectId: string,
  expiresIn: number = 3600,
): Promise<string> {
  if (!process.env.R2_BUCKET_NAME) {
    throw new Error("R2_BUCKET_NAME environment variable not set");
  }

  const objectKey = `projects/${projectId}/original.pdf`;

  try {
    const command = new GetObjectCommand({
      Bucket: process.env.R2_BUCKET_NAME,
      Key: objectKey,
    });

    const url = await getSignedUrl(s3Client, command, { expiresIn });
    return url;
  } catch (error) {
    const message = error instanceof Error ? error.message : "Unknown error";
    throw new Error(`Failed to generate presigned URL for PDF: ${message}`);
  }
}

/**
 * Validate that a presigned URL is still valid
 * (By checking if the expiration time has passed)
 *
 * @param url - Presigned URL to validate
 * @returns True if URL is valid (has not expired)
 */
export function isPresignedUrlValid(url: string): boolean {
  try {
    const urlObj = new URL(url);
    const expiresParam = urlObj.searchParams.get("X-Amz-Expires");
    const dateParam = urlObj.searchParams.get("X-Amz-Date");

    if (!expiresParam || !dateParam) {
      return false;
    }

    // Parse the ISO8601 date (format: YYYYMMDDTHHMMSSZ)
    const dateStr = dateParam;
    const year = parseInt(dateStr.substring(0, 4), 10);
    const month = parseInt(dateStr.substring(4, 6), 10) - 1; // JS months are 0-indexed
    const day = parseInt(dateStr.substring(6, 8), 10);
    const hour = parseInt(dateStr.substring(9, 11), 10);
    const minute = parseInt(dateStr.substring(11, 13), 10);
    const second = parseInt(dateStr.substring(13, 15), 10);

    const issuedAt = new Date(year, month, day, hour, minute, second);
    const expiresSeconds = parseInt(expiresParam, 10);
    const expiresAt = new Date(issuedAt.getTime() + expiresSeconds * 1000);

    return expiresAt > new Date();
  } catch {
    return false;
  }
}

/**
 * Upload a file to R2
 * Used by backend for storing PDFs and preprocessed images
 * Requires valid AWS credentials
 *
 * @param projectId - Project identifier
 * @param fileKey - Object key within project (e.g., "pages/page-001.png")
 * @param fileBuffer - Binary file content
 * @param contentType - MIME type (e.g., "image/png")
 * @returns Object key in R2
 */
export async function uploadToR2(
  projectId: string,
  fileKey: string,
  fileBuffer: Buffer,
  contentType: string,
): Promise<string> {
  if (!process.env.R2_BUCKET_NAME) {
    throw new Error("R2_BUCKET_NAME environment variable not set");
  }

  const objectKey = `projects/${projectId}/${fileKey}`;

  try {
    const { PutObjectCommand } = await import("@aws-sdk/client-s3");
    const command = new PutObjectCommand({
      Bucket: process.env.R2_BUCKET_NAME,
      Key: objectKey,
      Body: fileBuffer,
      ContentType: contentType,
    });

    await s3Client.send(command);
    return objectKey;
  } catch (error) {
    const message = error instanceof Error ? error.message : "Unknown error";
    throw new Error(`Failed to upload to R2: ${message}`);
  }
}
