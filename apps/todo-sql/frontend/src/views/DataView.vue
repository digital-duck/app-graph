<script setup lang="ts">
import { computed, ref } from 'vue'
import { exportData, importData } from '../adminApi'
import type { ExportFile, ImportResult } from '../adminApi'
import { ApiError } from '../http'
import { endSession } from '../session'

const busy = ref(false)
const error = ref('')
const pendingFile = ref<ExportFile | null>(null)
const pendingName = ref('')
const confirming = ref(false)
const importedRows = ref<number | null>(null)

const summary = computed(() => {
  if (!pendingFile.value) return ''
  const parts = Object.entries(pendingFile.value.tables)
    .filter(([, rows]) => Array.isArray(rows) && rows.length > 0)
    .map(([name, rows]) => `${rows.length} ${name}`)
  return `${pendingName.value}: ${parts.length ? parts.join(', ') : 'no rows'}`
})

async function onExport(): Promise<void> {
  busy.value = true
  error.value = ''
  try {
    const data = await exportData()
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `todo-sql-${data.exported_at.slice(0, 10)}.json`
    link.click()
    URL.revokeObjectURL(url)
  } catch {
    error.value = 'Could not export. Are you an admin, and is the backend running?'
  } finally {
    busy.value = false
  }
}

function isExportFile(value: unknown): value is ExportFile {
  if (typeof value !== 'object' || value === null) return false
  const candidate = value as Record<string, unknown>
  return (
    candidate.format === 'todo-sql-export' &&
    typeof candidate.tables === 'object' &&
    candidate.tables !== null
  )
}

async function onFileChosen(event: Event): Promise<void> {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  pendingFile.value = null
  pendingName.value = ''
  confirming.value = false
  importedRows.value = null
  error.value = ''
  if (!file) return
  try {
    const parsed: unknown = JSON.parse(await file.text())
    if (!isExportFile(parsed)) throw new Error('invalid')
    pendingFile.value = parsed
    pendingName.value = file.name
  } catch {
    error.value = 'That is not a todo-sql export file.'
  }
}

async function onImport(): Promise<void> {
  if (!pendingFile.value) return
  if (!confirming.value) {
    confirming.value = true
    return
  }
  busy.value = true
  error.value = ''
  try {
    const result: ImportResult = await importData(pendingFile.value)
    importedRows.value = Object.values(result.rows).reduce((sum, n) => sum + n, 0)
    pendingFile.value = null
    confirming.value = false
  } catch (e) {
    confirming.value = false
    error.value =
      e instanceof ApiError && e.status === 422
        ? 'The file was refused, and nothing was changed: it is not valid for this version of the app.'
        : 'Could not import. Nothing was changed.'
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <main class="page">
    <header class="page-header">
      <h1>Data</h1>
    </header>

    <p v-if="error" class="page-error" role="alert">{{ error }}</p>

    <section class="panel">
      <div class="panel-header">
        <h2>Export</h2>
      </div>
      <button type="button" class="button-primary data-export" :disabled="busy" @click="onExport">
        Export all data
      </button>
    </section>

    <section class="panel">
      <div class="panel-header">
        <h2>Import</h2>
      </div>
      <input type="file" name="file" accept="application/json,.json" @change="onFileChosen" />
      <p v-if="pendingFile" class="data-summary">{{ summary }}</p>
      <div class="actions">
        <button
          type="button"
          class="button-primary data-import"
          :disabled="!pendingFile || busy"
          @click="onImport"
        >
          {{ confirming ? 'Replace everything now' : 'Import' }}
        </button>
        <button
          v-if="confirming"
          type="button"
          class="button-secondary data-keep"
          @click="confirming = false"
        >
          Cancel
        </button>
      </div>
      <div v-if="importedRows !== null" class="data-done" role="status">
        Imported {{ importedRows }} rows.
        <button type="button" class="button-primary data-signin" @click="endSession()">
          Sign in again
        </button>
      </div>
    </section>
  </main>
</template>