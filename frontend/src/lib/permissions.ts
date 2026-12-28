/** Mirrors backend Permission enum (identity/authorization.py). Keep in sync. */
export const PERMISSIONS = [
  "read", "write", "post_journal", "close_period",
  "tax_prepare", "tax_approve", "tax_file_manual",
  "approve_sensitive", "manage_users", "manage_hotel",
  "view_audit", "export_data",
] as const;

export type Permission = (typeof PERMISSIONS)[number];

const ROLE_PERMISSIONS: Record<string, Permission[]> = {
  owner: [...PERMISSIONS],
  admin: [...PERMISSIONS],
  finance_manager: [
    "read", "write", "post_journal", "close_period",
    "tax_prepare", "tax_approve", "tax_file_manual", "approve_sensitive",
    "view_audit", "export_data",
  ],
  accountant: ["read", "write", "post_journal", "tax_prepare"],
  hotel_manager: ["read", "write", "manage_hotel"],
  viewer: ["read"],
};

export function hasPermission(roles: string[] | undefined, permission: Permission): boolean {
  if (!roles) return false;
  return roles.some((r) => (ROLE_PERMISSIONS[r] || []).includes(permission));
}
