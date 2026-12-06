<script setup lang="ts">
import { computed, ref } from 'vue'
import { exportData, importData } from '../adminApi'
import type { ExportFile, ImportResult } from '../adminApi'
import { ApiError } from '../http'
import { endSession } from '../session'

const error = ref<string>('')
const busy = ref<boolean>(false)
const file = ref<ExportFile | null>(null)
const fileName = ref<string>('')
const confirming = ref<boolean>(false)
const result = ref<ImportResult | null>(null)

const summary = computed(() => {
  const tables = file.value?.tables ?? {}
  return Object.entries(tables).filter(([, rows]) => rows.length > 0).map(([name, rows]) => `${rows.length} ${name}`).join(', ')
})

async function onExport() {
  busy.value = true
  try {
    const data = await exportData()
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
    const link = document.createElement('a')
    link.href = URL.createObjectURL(blob)
    link.download = `todo-sql-${data.exported_at.slice(0, 10)}.json`
    link.click()
    URL.revokeObjectURL(link.href)
    error.value = ''
  } catch {
    error.value = 'Could not export. Are you an admin, and is the backend running?'
  }
  busy.value = false
}

async function onPick(event: Event) {
  const picked = (event.target as HTMLInputElement).files?.[0]
  file.value = null
  confirming.value = false
  result.value = null
  if (!picked) return
  try {
    const data = JSON.parse(await picked.text()) as ExportFile
    if (data.format !== 'todo-sql-export' || typeof data.tables !== 'object' || data.tables === null) throw new Error('format')
    file.value = data
    fileName.value = picked.name
    error.value = ''
  } catch {
    error.value = 'That is not a todo-sql export file.'
  }
}

async function onImport() {
  if (!file.value) return
  if (!confirming.value) {
    confirming.value = true
    return
  }
  busy.value = true
  try {
    result.value = await importData(file.value)
    file.value = null
    error.value = ''
  } catch (failure) {
    error.value =
      failure instanceof ApiError && failure.status === 422
        ? 'The file was refused, and nothing was changed: it is not valid for this version of the app.'
        : 'Could not import. Nothing was changed.'
  }
  confirming.value = false
  busy.value = false
}
</script>

<template>
  <main class="page">
    <header class="page-header">
      <h1>Data</h1>
    </header>
    <p v-if="error" class="page-error" role="alert">{{ error }}</p>

    <section class="panel">
      <h2>Export</h2>
      <p class="muted">Everything in one JSON file: accounts (with password hashes, so keep it private), projects, tasks, notes, contacts and history.</p>
      <div class="actions">
        <button type="button" class="button-primary data-export" :disabled="busy" @click="onExport">Export all data</button>
      </div>
    </section>

    <section class="panel">
      <h2>Import</h2>
      <p class="muted">Replaces everything here with the contents of an export file, all or nothing. Accounts come from the file, so you sign in again afterwards.</p>
      <label class="field">
        Export file
        <input type="file" name="file" accept="application/json,.json" @change="onPick" />
      </label>
      <p v-if="file" class="data-summary">{{ fileName }}: {{ summary || 'no rows' }}</p>
      <div class="actions">
        <button type="button" class="button-primary data-import" :disabled="!file || busy" @click="onImport">
          {{ confirming ? 'Replace everything now' : 'Import' }}
        </button>
        <button v-if="confirming" type="button" class="button-secondary data-keep" @click="confirming = false">Cancel</button>
      </div>
      <div v-if="result" class="data-done" role="status">
        <p>Imported {{ Object.values(result.rows).reduce((a, b) => a + b, 0) }} rows.</p>
        <button type="button" class="button-primary data-signin" @click="endSession">Sign in again</button>
      </div>
    </section>
  </main>
</template>
