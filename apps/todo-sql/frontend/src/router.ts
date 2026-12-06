import { createRouter, createWebHistory } from 'vue-router';
import type { Router, RouterHistory } from 'vue-router';
import { sessionToken } from './session';
import DataView from './views/DataView.vue';
import ContactsView from './views/ContactsView.vue';
import LoginView from './views/LoginView.vue';
import ProjectsView from './views/ProjectsView.vue';
import ProjectView from './views/ProjectView.vue';
import NotesView from './views/NotesView.vue';
import ReportsView from './views/ReportsView.vue';
import TasksView from './views/TasksView.vue';
import SearchView from './views/SearchView.vue';
import UsersView from './views/UsersView.vue';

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
      { path: '/notes', name: 'notes', component: NotesView },
      { path: '/contacts', name: 'contacts', component: ContactsView },
      { path: '/reports', name: 'reports', component: ReportsView },
      { path: '/search', name: 'search', component: SearchView },
      // the backend refuses these requests from anyone but an admin
      { path: '/users', name: 'users', component: UsersView },
      { path: '/data', name: 'data', component: DataView },
      { path: '/:unknown(.*)*', redirect: '/projects' },
    ],
  });

  // convenience only: the backend is what refuses requests without a valid token
  router.beforeEach((to) => {
    if (!to.meta.public && !sessionToken.value) return { name: 'login', query: { redirect: to.fullPath } };
    if (to.name === 'login' && sessionToken.value) return { name: 'projects' };
    return true;
  });

  return router;
}
