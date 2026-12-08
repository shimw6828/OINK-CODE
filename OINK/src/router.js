import { createRouter, createWebHistory } from 'vue-router'
import HomePage from './pages/HomePage.vue'
import TrackPage from './pages/TrackPage.vue'
import ThreeDPage from './pages/ThreeDPage.vue'
import DemoResultPage from './pages/DemoResultPage.vue'
import JobWaitingPage from './pages/JobWaitingPage.vue'
import JobResultPage from './pages/JobResultPage.vue'

export const routes = [
  { path: '/', name: 'home', component: HomePage },
  { path: '/predict/track', name: 'track', component: TrackPage },
  { path: '/predict/3d', name: 'three-d', component: ThreeDPage },
  { path: '/demo/result', name: 'demo-result', component: DemoResultPage },
  { path: '/jobs/:jobId/wait', name: 'job-wait', component: JobWaitingPage },
  { path: '/jobs/:jobId/result', name: 'job-result', component: JobResultPage },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({ history: createWebHistory(import.meta.env.BASE_URL), routes })

router.afterEach((to) => {
  window.scrollTo(0, 0)
})

export default router
