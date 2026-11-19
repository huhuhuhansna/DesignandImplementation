<template>
  <div :class="['app-wrapper min-h-screen flex bg-[var(--color-bg)] text-[var(--color-text)]', 'role-' + (store.user?.role || 'owner')]">
    <!-- ========== 侧边栏（PC 固定 / 移动抽屉） ========== -->
    <!-- 遮罩层（仅移动端） -->
    <div
      v-if="isMobile && sidebarOpen"
      class="fixed inset-0 z-30 bg-black/40 lg:hidden"
      @click="sidebarOpen = false"
    />

    <aside
      :class="[
        'fixed lg:sticky top-0 left-0 z-40 h-screen w-64 shrink-0 transform transition-transform duration-300',
        'bg-[var(--color-bg-sidebar)] border-r border-[var(--color-border)]',
        isMobile && !sidebarOpen ? '-translate-x-full' : 'translate-x-0'
      ]"
    >
      <!-- Logo 区 -->
      <div class="flex h-16 items-center gap-2 px-5 border-b border-[var(--color-border)]">
        <div
          class="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-[var(--color-primary)] to-[var(--color-secondary)] text-white shadow-md"
        >
          <i class="fa-solid fa-paw" />
        </div>
        <div>
          <h1 class="text-sm font-bold leading-tight">宠物健康系统</h1>
          <p class="text-[10px] text-[var(--color-text-muted)] leading-tight">Pet Health System</p>
        </div>
      </div>

      <!-- 菜单 -->
      <nav class="p-3 space-y-1 overflow-y-auto" style="height: calc(100% - 64px)">
        <button
          v-for="item in menuItems"
          :key="item.path"
          :class="[
            'w-full flex items-center gap-3 rounded-xl px-4 py-3 text-sm transition-all duration-200',
            'hover:bg-[var(--color-primary-light)] hover:text-[var(--color-primary-dark)]',
            activePath === item.path
              ? 'bg-[var(--color-primary)] text-white shadow-md hover:bg-[var(--color-primary-dark)] hover:text-white'
              : 'text-[var(--color-text-secondary)]'
          ]"
          @click="go(item.path)"
        >
          <i :class="item.icon" class="w-5 text-center" />
          <span class="flex-1 text-left">{{ item.title }}</span>
          <span
            v-if="item.path === '/reminder' && unread > 0"
            class="flex h-5 min-w-5 items-center justify-center rounded-full bg-[var(--color-danger)] px-1.5 text-[10px] font-bold text-white animate-pulse"
          >
            {{ unread > 99 ? '99+' : unread }}
          </span>
        </button>
      </nav>
    </aside>

    <!-- ========== 主内容区 ========== -->
    <div class="flex-1 flex flex-col min-w-0">
      <!-- 顶栏 -->
      <header
        class="sticky top-0 z-20 flex h-16 items-center justify-between gap-3 border-b border-[var(--color-border)] bg-[var(--color-bg-elevated)]/80 px-4 lg:px-6 backdrop-blur-md"
      >
        <!-- 左：汉堡按钮 + 页面标题 -->
        <div class="flex items-center gap-3">
          <button
            class="lg:hidden flex h-10 w-10 items-center justify-center rounded-xl hover:bg-[var(--color-border-light)] transition-colors"
            @click="sidebarOpen = true"
            aria-label="打开菜单"
          >
            <i class="fa-solid fa-bars" />
          </button>
          <h2 class="text-base lg:text-lg font-semibold truncate">
            {{ pageTitle }}
          </h2>
        </div>

        <!-- 右：提醒、暗黑、用户 -->
        <div class="flex items-center gap-1 lg:gap-2">
          <!-- 提醒快捷入口 -->
          <router-link
            to="/reminder"
            class="relative flex h-10 w-10 items-center justify-center rounded-xl hover:bg-[var(--color-border-light)] transition-colors"
          >
            <i class="fa-solid fa-bell" />
            <span
              v-if="unread > 0"
              class="absolute top-1.5 right-1.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-[var(--color-danger)] px-1 text-[9px] font-bold text-white"
            >
              {{ unread > 99 ? '99+' : unread }}
            </span>
          </router-link>

          <!-- 暗黑模式切换 -->
          <button
            class="flex h-10 w-10 items-center justify-center rounded-xl hover:bg-[var(--color-border-light)] transition-colors"
            :title="ui.isDark ? '切换浅色' : '切换深色'"
            @click="ui.toggleDark()"
          >
            <i :class="ui.isDark ? 'fa-solid fa-sun' : 'fa-solid fa-moon'" />
          </button>

          <!-- 用户信息 -->
          <el-dropdown trigger="click" class="ml-1">
            <button class="flex items-center gap-2 h-10 px-2 lg:px-3 rounded-xl hover:bg-[var(--color-border-light)] transition-colors">
              <div
                class="flex h-8 w-8 items-center justify-center rounded-full bg-gradient-to-br from-[var(--color-primary)] to-[var(--color-secondary)] text-white text-xs font-bold"
              >
                {{ (store.user?.real_name || store.user?.username || '?')[0] }}
              </div>
              <span class="hidden sm:inline text-sm font-medium">
                {{ store.user?.real_name || store.user?.username }}
              </span>
              <el-tag
                v-if="isMobile"
                size="small"
                :type="roleTag"
                effect="light"
                class="!hidden lg:!inline-flex"
              >
                {{ roleName }}
              </el-tag>
              <i class="fa-solid fa-chevron-down text-xs text-[var(--color-text-muted)]" />
            </button>
            <template #dropdown>
              <el-dropdown-menu>
                <div class="px-4 py-2 text-xs text-[var(--color-text-muted)] border-b border-[var(--color-border)]">
                  <p>{{ roleName }}</p>
                  <p class="mt-0.5">{{ store.user?.username }}</p>
                </div>
                <el-dropdown-item @click="$router.push('/profile')">
                  <i class="fa-solid fa-user mr-2" />个人中心
                </el-dropdown-item>
                <el-dropdown-item divided @click="doLogout">
                  <i class="fa-solid fa-right-from-bracket mr-2 text-[var(--color-danger)]" />退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </header>

      <!-- 路由内容 -->
      <main class="flex-1 p-4 lg:p-6 overflow-x-hidden">
        <router-view :key="$route.fullPath" />
      </main>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore, useUiStore } from '../store/user'
import { getTodayCount } from '../api'

const router = useRouter()
const route = useRoute()
const store = useUserStore()
const ui = useUiStore()

// 移动端抽屉状态
const isMobile = ref(window.innerWidth < 1024)
const sidebarOpen = ref(false)

function handleResize() {
  isMobile.value = window.innerWidth < 1024
  if (!isMobile.value) sidebarOpen.value = false
}
window.addEventListener('resize', handleResize)

// 活跃菜单路径
const activePath = computed(() => {
  // /pets/:id 高亮宠物列表
  if (route.path.startsWith('/pets/')) return '/pets'
  return route.path
})

// 过滤掉无权限的菜单项，同时 title 按角色取 rolesMap
const menuItems = computed(() => {
  const all = router.options.routes.find(r => r.path === '/')?.children || []
  return all
    .filter(r => r.meta?.menu)
    .filter(r => !r.meta?.roles || r.meta.roles.includes(store.user?.role))
    .map(r => ({
      path: r.path,
      title: r.meta.rolesMap?.[store.user?.role] || r.meta.title,
      icon: r.meta.icon
    }))
})

// 顶栏页面标题（也按角色取 rolesMap）
const pageTitle = computed(() => {
  return route.meta.rolesMap?.[store.user?.role] || route.meta.title || '首页'
})

// 角色中文名
const roleName = computed(() => {
  const m = { owner: '宠物主人', doctor: '宠物医生', admin: '系统管理员' }
  return m[store.user?.role] || '未知'
})
const roleTag = computed(() => ({ owner: 'info', doctor: 'success', admin: 'danger' }[store.user?.role]))

// 未读提醒数
const unread = ref(0)
async function refreshUnread() {
  try {
    const res = await getTodayCount()
    unread.value = res.count ?? 0
  } catch { /* 静默失败 */ }
}
watch(() => route.path, () => {
  sidebarOpen.value = false
  refreshUnread()
})

function go(path) {
  router.push(path)
  sidebarOpen.value = false
}

function doLogout() {
  store.logout()
  router.push('/login')
}

onMounted(refreshUnread)
onUnmounted(() => window.removeEventListener('resize', handleResize))
</script>

<style scoped>
/* 侧边栏滚动条 */
nav::-webkit-scrollbar {
  width: 4px;
}
</style>
