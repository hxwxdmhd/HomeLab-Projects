export interface Project {
  id: string; name: string; product_id: string; priority: string; scope: string;
  implementation_status: string; source_path: string | null;
  evidence: { historical_status: string; runtime_verified: boolean };
}
export function validateCatalog(value: unknown): boolean;
export function listProjects(query?: { product?: string; q?: string; limit?: number; offset?: number }): { total: number; offset: number; limit: number; items: Project[] };
export function getProject(id: string): Project | null;
export function listProducts(): unknown[];
export function listWorkflows(): unknown;
export function canTransition(from: string, to: string, evidence?: Record<string, string>): boolean;
