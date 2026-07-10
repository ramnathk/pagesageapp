/**
 * Authorization utilities
 * Validates user permissions for projects and resources
 */

/**
 * Validate that a user has access to a specific project
 * In v1, all authenticated users can access all projects (admin view)
 * Future versions may implement granular permissions
 *
 * @param userId - User ID from JWT session
 * @param projectId - Project ID to check access for
 * @returns True if user can access this project
 */
export async function validateUserProjectAccess(
  userId: string,
  projectId: string,
): Promise<boolean> {
  // V1: Simple validation - user must be authenticated
  // TODO: In v2, check if user is in project collaborators list
  // TODO: Implement role-based access control (admin, editor, viewer)

  if (!userId || !projectId) {
    return false;
  }

  try {
    // Future: Query GitHub to check if user is collaborator on project repo
    // For now, authenticated access means full access to all projects
    return true;
  } catch {
    return false;
  }
}

/**
 * Validate that a user can edit a specific page
 * Checks project access + page ownership/lock status
 *
 * @param userId - User ID from JWT session
 * @param projectId - Project ID
 * @param pageIndex - Page being edited
 * @returns True if user can edit this page
 */
export async function validateUserCanEditPage(
  userId: string,
  projectId: string,
  pageIndex: number,
): Promise<boolean> {
  // First check project access
  const hasProjectAccess = await validateUserProjectAccess(userId, projectId);
  if (!hasProjectAccess) {
    return false;
  }

  // V1: No page-level locking
  // TODO: In v2, check if page is locked by another user
  // TODO: Implement page locks with timeout

  return true;
}

/**
 * Validate that a user can create a presigned URL for a page
 * Same as viewing - requires project access
 *
 * @param userId - User ID from JWT session
 * @param projectId - Project ID
 * @returns True if user can view/download this page
 */
export async function validateUserCanViewPage(
  userId: string,
  projectId: string,
): Promise<boolean> {
  return validateUserProjectAccess(userId, projectId);
}
