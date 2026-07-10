/**
 * GET /api/page/[pageIndex]/image
 * Generate a presigned URL for a page image
 *
 * Security: Validates user has access to the project before returning URL
 * - Presigned URLs are valid for 60 minutes
 * - Backend regenerates a fresh URL on each page load
 * - Prevents bucket enumeration / unauthorized image access
 *
 * Query params:
 *   - projectId: Project identifier (required)
 *   - expiresIn: Expiration time in seconds (optional, default: 3600)
 */

import type { RequestHandler } from "@sveltejs/kit";
import { getPresignedImageUrl } from "$lib/services/r2";
import { validateUserProjectAccess } from "$lib/server/authorization";

export const GET: RequestHandler = async ({ params, url, locals }) => {
  try {
    // Get user from session (validated by hooks.server.ts)
    const user = locals.user;
    if (!user) {
      return new Response(
        JSON.stringify({ error: "Unauthorized - Please log in" }),
        { status: 401, headers: { "Content-Type": "application/json" } },
      );
    }

    // Get query parameters
    const projectId = url.searchParams.get("projectId");
    const expiresInParam = url.searchParams.get("expiresIn");

    if (!projectId) {
      return new Response(
        JSON.stringify({ error: "Missing projectId query parameter" }),
        { status: 400, headers: { "Content-Type": "application/json" } },
      );
    }

    // Parse pageIndex from URL path
    const pageIndex = parseInt(params.pageIndex || "0", 10);
    if (isNaN(pageIndex) || pageIndex < 0) {
      return new Response(
        JSON.stringify({ error: "Invalid pageIndex parameter" }),
        { status: 400, headers: { "Content-Type": "application/json" } },
      );
    }

    // Validate expiration parameter (if provided)
    let expiresIn = 3600; // Default 60 minutes
    if (expiresInParam) {
      const parsed = parseInt(expiresInParam, 10);
      if (!isNaN(parsed) && parsed > 0 && parsed <= 86400) {
        // Allow 1 second to 24 hours
        expiresIn = parsed;
      }
    }

    // Validate user has access to this project
    const hasAccess = await validateUserProjectAccess(user.userId, projectId);
    if (!hasAccess) {
      return new Response(
        JSON.stringify({ error: "Forbidden - No access to this project" }),
        { status: 403, headers: { "Content-Type": "application/json" } },
      );
    }

    // Generate presigned URL
    const presignedUrl = await getPresignedImageUrl(
      projectId,
      pageIndex,
      expiresIn,
    );

    // Return URL with metadata
    return new Response(
      JSON.stringify({
        success: true,
        url: presignedUrl,
        expiresIn,
        expiresAt: new Date(Date.now() + expiresIn * 1000).toISOString(),
      }),
      {
        status: 200,
        headers: { "Content-Type": "application/json" },
      },
    );
  } catch (error) {
    console.error("Error generating presigned URL:", error);

    const message = error instanceof Error ? error.message : "Unknown error";
    return new Response(
      JSON.stringify({
        error: "Failed to generate presigned URL",
        details: message,
      }),
      {
        status: 500,
        headers: { "Content-Type": "application/json" },
      },
    );
  }
};
