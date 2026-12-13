import { createApp } from 'vue';
import App from './App.vue';
import { createAppRouter } from './router';
import './styles/tokens.css';
import './styles/base.css';
import './styles/shell.css';
import './styles/auth.css';
import './styles/tasks.css';
import './styles/projects.css';

createApp(App).use(createAppRouter()).mount('#app');