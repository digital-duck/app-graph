import { request } from './http'

export interface ExportFile {
  format: string
  version: number
  schema_version: number
  exported_at: string
  tables: Record<string, Record<string, unknown>[]>
}

export interface ImportResult {
  schema_version: number
  rows: Record<string, number>
}

export function exportData(): Promise<ExportFile> {
  return request<ExportFile>('/admin/export')
}

export function importData(data: ExportFile): Promise<ImportResult> {
  return request<ImportResult>('/admin/import', {
    method: 'POST',
    body: JSON.stringify(data),
  })
}