import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

export const useUserStore = defineStore('user', () => {
  const token = ref(localStorage.getItem('token') || '')
  let saved = null
  try {
    saved = JSON.parse(localStorage.getItem('user') || 'null')
  } catch {
    saved = null
  }
  const user = ref(saved)

  function setLogin(data) {
    token.value = data.token
    user.value = data.user
    localStorage.setItem('token', data.token)
    localStorage.setItem('user', JSON.stringify(data.user))
  }

  function setUser(data) {
    user.value = { ...user.value, ...data }
    localStorage.setItem('user', JSON.stringify(user.value))
  }

  function logout() {
    token.value = ''
    user.value = null
    localStorage.removeItem('token')
    localStorage.removeItem('user')
  }

  const isAdmin = computed(() => user.value?.role === 'admin')
  const isDoctor = computed(() => user.value?.role === 'doctor')
  const isOwner = computed(() => user.value?.role === 'owner')

  return { token, user, setLogin, setUser, logout, isAdmin, isDoctor, isOwner }
})

/* ========== 全局 UI 设置（暗黑模式） ========== */
export const useUiStore = defineStore('ui', () => {
  const isDark = ref(document.body.classList.contains('dark'))

  function toggleDark() {
    isDark.value = !isDark.value
    if (isDark.value) {
      document.body.classList.add('dark')
      localStorage.setItem('pet-theme', 'dark')
    } else {
      document.body.classList.remove('dark')
      localStorage.setItem('pet-theme', 'light')
    }
  }

  function setDark(v) {
    isDark.value = !!v
    if (v) {
      document.body.classList.add('dark')
      localStorage.setItem('pet-theme', 'dark')
    } else {
      document.body.classList.remove('dark')
      localStorage.setItem('pet-theme', 'light')
    }
  }

  return { isDark, toggleDark, setDark }
})
