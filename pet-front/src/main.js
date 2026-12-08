import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import zhCn from 'element-plus/es/locale/lang/zh-cn'

// 引入全局样式（Tailwind + 主题变量）
import './style.css'
import '@fortawesome/fontawesome-free/css/all.min.css'

import App from './App.vue'
import router from './router'

const app = createApp(App)

// Pinia
const pinia = createPinia()
app.use(pinia)

// 路由
app.use(router)

// Element Plus 中文
app.use(ElementPlus, { locale: zhCn })

/* ========== 暗黑模式初始化 ========== */
// 读取本地存储或系统偏好
function initDarkMode() {
  const saved = localStorage.getItem('pet-theme')
  if (saved === 'dark') {
    document.body.classList.add('dark')
  } else if (!saved && window.matchMedia('(prefers-color-scheme: dark)').matches) {
    document.body.classList.add('dark')
    localStorage.setItem('pet-theme', 'dark')
  }
}
initDarkMode()

app.mount('#app')
