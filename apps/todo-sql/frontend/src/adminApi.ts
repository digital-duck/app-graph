import { request } from './http';

// everything the app holds, by table name; ids are kept so the links between rows survive
export interface ExportFile {
  format: string;
  version: number;
  schema_version: number;
  exported_at: string;
  tables: Record<string, Record<string, unknown>[]>;
}

export interface ImportResult {
  schema_version: number;
  rows: Record<string, number>; // rows imported, by table
}

// admins only; the file holds password hashes
export function exportData(): Promise<ExportFile> {
  return request<ExportFile>('/admin/export');
}

// admins only; REPLACES all data with the file's, all or nothing (422 when the file is not valid)
export function importData(data: ExportFile): Promise<ImportResult> {
  return request<ImportResult>('/admin/import', { method: 'POST', body: JSON.stringify(data) });
}
