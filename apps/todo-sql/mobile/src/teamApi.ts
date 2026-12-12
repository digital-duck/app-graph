// src/teamApi.ts
import { request } from './http'
import type { Role } from './projectsApi'

export type Member = { user_id: number; email: string; role: Role }

export type MilestoneInput = { name: string; due_date: string | null }

export type Milestone = MilestoneInput & {
  id: number
  project_id: number
  task_count: number
  done_count: number
}

export async function listMembers(projectId: number): Promise<Member[]> {
  const response = await request(`/projects/${projectId}/members`)
  return (await response.json()) as Member[]
}

export async function addMember(projectId: number, email: string, role: Role): Promise<Member> {
  const response = await request(`/projects/${projectId}/members`, {
    method: 'POST',
    body: { email, role },
  })
  return (await response.json()) as Member
}

export async function setMemberRole(projectId: number, userId: number, role: Role): Promise<Member> {
  const response = await request(`/projects/${projectId}/members/${userId}`, {
    method: 'PUT',
    body: { role },
  })
  return (await response.json()) as Member
}

export async function removeMember(projectId: number, userId: number): Promise<void> {
  await request(`/projects/${projectId}/members/${userId}`, { method: 'DELETE' })
}

export async function listMilestones(projectId: number): Promise<Milestone[]> {
  const response = await request(`/projects/${projectId}/milestones`)
  return (await response.json()) as Milestone[]
}

export async function createMilestone(projectId: number, input: MilestoneInput): Promise<Milestone> {
  const response = await request(`/projects/${projectId}/milestones`, {
    method: 'POST',
    body: input,
  })
  return (await response.json()) as Milestone
}

export async function updateMilestone(
  projectId: number,
  id: number,
  input: MilestoneInput,
): Promise<Milestone> {
  const response = await request(`/projects/${projectId}/milestones/${id}`, {
    method: 'PUT',
    body: input,
  })
  return (await response.json()) as Milestone
}

export async function deleteMilestone(projectId: number, id: number): Promise<void> {
  await request(`/projects/${projectId}/milestones/${id}`, { method: 'DELETE' })
}