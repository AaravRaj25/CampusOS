export type UserRole = "student" | "faculty" | "admin";

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  avatar_url: string | null;
  department: string | null;
  created_at: string;
}
