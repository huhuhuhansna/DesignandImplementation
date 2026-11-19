<template>
  <div
    class="min-h-screen flex items-center justify-center p-4 relative overflow-hidden"
  >
    <!-- 背景装饰 -->
    <div
      class="pointer-events-none absolute inset-0 bg-gradient-to-br from-[var(--color-primary-light)]/40 via-transparent to-[var(--color-secondary-light)]/40"
    />
    <div
      class="pointer-events-none absolute -top-20 -left-20 h-64 w-64 rounded-full bg-[var(--color-primary)]/10 blur-3xl"
    />
    <div
      class="pointer-events-none absolute -bottom-20 -right-20 h-64 w-64 rounded-full bg-[var(--color-secondary)]/10 blur-3xl"
    />

    <!-- 登录卡片 -->
    <div
      class="relative w-full max-w-md rounded-3xl border border-[var(--color-border)] bg-[var(--color-bg-card)]/90 p-6 sm:p-8 shadow-2xl backdrop-blur-xl"
    >
      <!-- Logo -->
      <div class="flex flex-col items-center mb-6">
        <div
          class="flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-br from-[var(--color-primary)] to-[var(--color-secondary)] text-white text-2xl shadow-lg"
        >
          <i class="fa-solid fa-paw" />
        </div>
        <h1 class="mt-4 text-xl sm:text-2xl font-bold text-[var(--color-text)]">
          宠物健康档案系统
        </h1>
        <p class="mt-1 text-xs sm:text-sm text-[var(--color-text-muted)]">
          记录爱宠成长，守护每一份陪伴
        </p>
      </div>

      <!-- Tab -->
      <div class="mb-5 flex rounded-xl bg-[var(--color-bg-elevated)] p-1">
        <button
          :class="[
            'flex-1 rounded-lg py-2 text-sm font-medium transition-all',
            tab === 'login'
              ? 'bg-[var(--color-primary)] text-white shadow'
              : 'text-[var(--color-text-secondary)] hover:text-[var(--color-text)]'
          ]"
          @click="tab = 'login'"
        >
          <i class="fa-solid fa-right-to-bracket mr-1" />登录
        </button>
        <button
          :class="[
            'flex-1 rounded-lg py-2 text-sm font-medium transition-all',
            tab === 'reg'
              ? 'bg-[var(--color-primary)] text-white shadow'
              : 'text-[var(--color-text-secondary)] hover:text-[var(--color-text)]'
          ]"
          @click="tab = 'reg'"
        >
          <i class="fa-solid fa-user-plus mr-1" />注册
        </button>
      </div>

      <!-- 登录表单 -->
      <form v-if="tab === 'login'" class="space-y-4" @submit.prevent="doLogin">
        <div>
          <label class="mb-1.5 block text-xs font-medium text-[var(--color-text-secondary)]">
            用户名
          </label>
          <div class="relative">
            <i
              class="fa-solid fa-user absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-text-muted)] text-sm"
            />
            <input
              v-model="form.username"
              type="text"
              placeholder="请输入用户名"
              class="w-full h-11 rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-elevated)] pl-9 pr-3 text-sm outline-none transition-all placeholder:text-[var(--color-text-muted)] focus:border-[var(--color-primary)] focus:ring-2 focus:ring-[var(--color-primary)]/20"
            />
          </div>
        </div>
        <div>
          <label class="mb-1.5 block text-xs font-medium text-[var(--color-text-secondary)]">
            密码
          </label>
          <div class="relative">
            <i
              class="fa-solid fa-lock absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-text-muted)] text-sm"
            />
            <input
              v-model="form.password"
              type="password"
              placeholder="请输入密码"
              class="w-full h-11 rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-elevated)] pl-9 pr-3 text-sm outline-none transition-all placeholder:text-[var(--color-text-muted)] focus:border-[var(--color-primary)] focus:ring-2 focus:ring-[var(--color-primary)]/20"
              @keyup.enter="doLogin"
            />
          </div>
        </div>
        <button
          type="submit"
          class="relative w-full h-11 rounded-xl bg-gradient-to-r from-[var(--color-primary)] to-[var(--color-primary-dark)] text-white text-sm font-medium shadow-md transition-all hover:shadow-lg hover:-translate-y-0.5 active:translate-y-0 disabled:opacity-60"
          :disabled="loading"
        >
          <span v-if="loading">
            <i class="fa-solid fa-circle-notch fa-spin mr-2" />登录中...
          </span>
          <span v-else>登 录</span>
        </button>
      </form>

      <!-- 注册表单 -->
      <form v-else class="space-y-4" @submit.prevent="doRegister">
        <div>
          <label class="mb-1.5 block text-xs font-medium text-[var(--color-text-secondary)]">用户名</label>
          <input v-model="regForm.username" type="text" placeholder="至少 3 位" class="form-input" />
        </div>
        <div>
          <label class="mb-1.5 block text-xs font-medium text-[var(--color-text-secondary)]">密码</label>
          <input v-model="regForm.password" type="password" placeholder="至少 6 位" class="form-input" />
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="mb-1.5 block text-xs font-medium text-[var(--color-text-secondary)]">姓名</label>
            <input v-model="regForm.real_name" type="text" class="form-input" />
          </div>
          <div>
            <label class="mb-1.5 block text-xs font-medium text-[var(--color-text-secondary)]">手机号</label>
            <input v-model="regForm.phone" type="text" class="form-input" />
          </div>
        </div>
        <button
          type="submit"
          class="w-full h-11 rounded-xl bg-gradient-to-r from-[var(--color-secondary)] to-[var(--color-secondary-dark)] text-white text-sm font-medium shadow-md transition-all hover:shadow-lg hover:-translate-y-0.5"
        >
          <i class="fa-solid fa-paw mr-2" />注册为主人账号
        </button>
      </form>

      <!-- 测试账号提示 -->
      <div
        class="mt-5 rounded-xl border border-dashed border-[var(--color-border)] bg-[var(--color-bg-elevated)]/60 p-3 text-center text-[11px] text-[var(--color-text-muted)] leading-relaxed"
      >
        <i class="fa-solid fa-key mr-1" />
        admin / admin123 &nbsp;·&nbsp; doctor01 / 123456 &nbsp;·&nbsp; owner01 / 123456
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { login, register } from '../api'
import { useUserStore } from '../store/user'

const router = useRouter()
const route = useRoute()
const store = useUserStore()

const tab = ref('login')
const loading = ref(false)
const form = reactive({ username: '', password: '' })
const regForm = reactive({ username: '', password: '', real_name: '', phone: '' })

async function doLogin() {
  if (!form.username || !form.password) {
    ElMessage.warning('用户名和密码不能为空')
    return
  }
  loading.value = true
  try {
    const res = await login(form)
    store.setLogin(res)
    ElMessage.success('登录成功，欢迎回来')
    const redirect = route.query.redirect || '/dashboard'
    router.replace(redirect)
  } finally {
    loading.value = false
  }
}

async function doRegister() {
  if (!regForm.username || !regForm.password) {
    ElMessage.warning('用户名和密码不能为空')
    return
  }
  if (regForm.username.length < 3) { ElMessage.warning('用户名至少 3 位'); return }
  if (regForm.password.length < 6) { ElMessage.warning('密码至少 6 位'); return }

  await register(regForm)
  ElMessage.success('注册成功，请登录')
  tab.value = 'login'
  form.username = regForm.username
  regForm.username = ''
  regForm.password = ''
}
</script>

<style scoped>
.form-input {
  width: 100%;
  height: 2.75rem;
  border-radius: 0.75rem;
  border: 1px solid var(--color-border);
  background-color: var(--color-bg-elevated);
  padding: 0 0.75rem;
  font-size: 0.875rem;
  outline: none;
  transition: all 0.15s ease;
  color: var(--color-text);
}
.form-input::placeholder {
  color: var(--color-text-muted);
}
.form-input:focus {
  border-color: var(--color-primary);
  box-shadow: 0 0 0 2px rgba(242, 153, 74, 0.2);
}
</style>
