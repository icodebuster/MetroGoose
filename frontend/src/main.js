import { createApp } from 'vue'
import App from './App.vue'
import { router } from './router'
import './styles.css'
import { applyDisplay } from './lib/display'
import { applyTheme } from './lib/theme'
import { setUnauthorizedHandler } from './lib/api'
import { clearSession } from './stores/auth'

applyDisplay()
applyTheme()

// A 401 from the API means the session ended: forget the user and open the sign-in page, keeping where they were.
setUnauthorizedHandler(() => {
  clearSession()
  const cur = router.currentRoute.value
  if (cur.name !== 'login') router.replace({ name: 'login', query: cur.fullPath && cur.fullPath !== '/' ? { next: cur.fullPath } : {} })
})

const app = createApp(App)
// Register the UI kit globally so pages can use <Btn>, <Card>, <DataTable> ... without imports.
for (const [path, mod] of Object.entries(import.meta.glob('./components/ui/*.vue', { eager: true }))) {
  app.component(path.split('/').pop().replace('.vue', ''), mod.default)
}
app.use(router).mount('#app')
