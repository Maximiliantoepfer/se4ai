import { createRouter, createWebHistory, type RouterHistory } from 'vue-router'
import HomeView from '../pages/HomeView.vue'

export function createAppRouter(history: RouterHistory = createWebHistory(import.meta.env.BASE_URL)) {
  return createRouter({
    history,
    routes: [{ path: '/', name: 'home', component: HomeView }],
  })
}
