// src/router.ts
import { createRouter, createWebHistory } from 'vue-router';
import type { Router, RouterHistory } from 'vue-router';
import LoginView from './views/LoginView.vue';
import ProjectsView from './views/ProjectsView.vue';
import ProjectView from './views/ProjectView.vue';
import UsersView from './views/UsersView.vue';
import DataView from './views/DataView.vue';
import TasksView from './views/TasksView.vue';
import NotesView from './views/NotesView.vue';
import ContactsView from './views/ContactsView.vue';
import { sessionToken } from './session';

export function createAppRouter(history: RouterHistory = createWebHistory()): Router {
  const router = createRouter({
    history,
    routes: [
      { path: '/login', name: 'login', component: LoginView, meta: { public: true } },
      { path: '/projects', name: 'projects', component: ProjectsView },
      {
        path: '/projects/:id(\\d+)',
        name: 'project',
        component: ProjectView,
        props: (route) => ({ projectId: Number(route.params.id) }),
      },
      { path: '/tasks', name: 'tasks', component: TasksView },
      { path: '/search', redirect: '/tasks' },
      { path: '/notes', name: 'notes', component: NotesView },
      { path: '/contacts', name: 'contacts', component: ContactsView },
      { path: '/reports', redirect: '/projects' },
      { path: '/users', name: 'users', component: UsersView },
      { path: '/data', name: 'data', component: DataView },
      { path: '/:pathMatch(.*)*', redirect: '/projects' },
    ],
  });

  router.beforeEach((to) => {
    const hasSession = sessionToken.value !== null;
    if (!to.meta.public && !hasSession) {
      return { name: 'login', query: { redirect: to.fullPath } };
    }
    if (to.name === 'login' && hasSession) {
      return { name: 'projects' };
    }
    return true;
  });

  return router;
}