<template>
  <div :class="['app-wrapper min-h-screen flex bg-[var(--color-bg)] text-[var(--color-text)]', 'role-' + (store.user?.role || 'owner')]">
    <!-- ========== 侧边栏（PC 固定 / 移动抽屉） ========== -->
    <!-- 遮罩层（仅移动端） -->
    <div
      v-if="!store.isOwner && isMobile && sidebarOpen"
      class="fixed inset-0 z-30 bg-black/40 lg:hidden"
      @click="sidebarOpen = false"
    />

    <aside
      v-if="!store.isOwner"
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
    <div
      class="flex flex-col min-w-0"
      :class="store.isOwner ? ['owner-shell', { 'owner-shell-assistant': activePath === '/assistant' }] : 'flex-1'"
    >
      <!-- 顶栏 -->
      <header
        class="sticky top-0 z-20 border-b border-[var(--color-border)] backdrop-blur-md"
        :class="store.isOwner ? 'owner-header' : 'flex h-16 items-center justify-between gap-3 bg-[var(--color-bg-elevated)]/80 px-4 lg:px-6'"
      >
        <!-- 左：汉堡按钮 + 页面标题 -->
        <router-link v-if="store.isOwner" to="/dashboard" class="owner-brand" aria-label="宠物小窝首页">
          <span class="owner-brand-icon"><i class="fa-solid fa-paw" aria-hidden="true" /></span>
          <span>宠物小窝</span>
        </router-link>
        <div v-else class="flex items-center gap-3">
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
            v-if="!store.isOwner"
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

      <nav v-if="store.isOwner" class="owner-nav" aria-label="主人端导航">
        <router-link
          v-for="item in ownerPrimary"
          :key="item.path"
          :to="item.path"
          class="owner-nav-link"
          :class="{ 'owner-nav-active': activePath === item.path }"
          :aria-current="activePath === item.path ? 'page' : undefined"
        >
          <i :class="ownerIcons[item.path]" aria-hidden="true" />
          <span>{{ item.title }}</span>
          <span v-if="item.path === '/reminder' && unread" class="owner-dot" aria-hidden="true" />
          <span v-if="item.path === '/reminder' && unread" class="sr-only">{{ unread }} 条未读</span>
        </router-link>
        <el-dropdown trigger="click" placement="top-end" @command="go">
          <button type="button" class="owner-nav-link" :class="{ 'owner-nav-active': ownerMoreActive }">
            <i class="fa-solid fa-ellipsis" aria-hidden="true" /><span>更多</span>
          </button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item v-for="item in ownerMore" :key="item.path" :command="item.path">
                <i :class="item.icon" class="mr-2" aria-hidden="true" />{{ item.title }}
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </nav>

      <!-- 路由内容 -->
      <main class="flex-1 overflow-x-hidden" :class="store.isOwner ? 'owner-content' : 'p-4 lg:p-6'">
        <router-view :key="$route.fullPath" />
      </main>

      <PetCompanion
        v-if="store.isOwner && store.user?.id"
        v-show="activePath !== '/assistant'"
        :key="store.user.id"
        :owner-id="store.user.id"
      />
    </div>
  </div>
</template>

<script setup>
import { computed, defineAsyncComponent, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore, useUiStore } from '../store/user'
import { getTodayCount } from '../api'

const PetCompanion = defineAsyncComponent(() => import('../components/PetCompanion.vue'))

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
      path: `/${r.path}`,
      title: r.meta.rolesMap?.[store.user?.role] || r.meta.title,
      icon: r.meta.icon
    }))
})

const ownerIcons = {
  '/dashboard': 'fa-solid fa-house',
  '/pets': 'fa-solid fa-paw',
  '/care': 'fa-solid fa-book-open',
  '/reminder': 'fa-regular fa-bell'
}
const ownerPrimary = computed(() => Object.keys(ownerIcons)
  .map(path => menuItems.value.find(item => item.path === path))
  .filter(Boolean))
const ownerMore = computed(() => menuItems.value.filter(item => !ownerIcons[item.path]))
const ownerMoreActive = computed(() => ownerMore.value.some(item => item.path === activePath.value))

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
let unreadRequest = 0
async function refreshUnread() {
  const version = ++unreadRequest
  try {
    const res = await getTodayCount()
    if (version === unreadRequest) unread.value = res.count ?? 0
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

onMounted(() => {
  window.addEventListener('pet-reminder:changed', refreshUnread)
  refreshUnread()
})
onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  window.removeEventListener('pet-reminder:changed', refreshUnread)
})
</script>

<style scoped>
/* 侧边栏滚动条 */
nav::-webkit-scrollbar {
  width: 4px;
}

.app-wrapper.role-owner {
  --owner-shell-width: 560px;
  --owner-bottom-bar: calc(55px + max(6px, env(safe-area-inset-bottom, 0px)));
  background: color-mix(in srgb, var(--color-secondary), var(--color-bg) 94%);
}
.owner-shell {
  width: min(100%, var(--owner-shell-width));
  min-height: 100dvh;
  margin-inline: auto;
  background: var(--color-bg);
}
@media (min-width: 960px) {
  .owner-shell-assistant {
    --owner-shell-width: 1080px;
  }
}
.owner-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  min-height: 62px;
  padding: env(safe-area-inset-top, 0px) 17px 0;
  background: color-mix(in srgb, var(--color-bg-elevated), transparent 7%);
}
.owner-brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  white-space: nowrap;
  color: var(--color-text);
  font-size: 17px;
  font-weight: 750;
}
.owner-brand-icon {
  display: grid;
  width: 36px;
  height: 36px;
  place-items: center;
  border-radius: 13px;
  background: var(--color-secondary-light);
  color: #35624a;
}
.owner-nav {
  position: fixed;
  z-index: 40;
  bottom: 0;
  left: 50%;
  transform: translateX(-50%);
  width: min(100%, var(--owner-shell-width));
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  align-items: center;
  gap: 3px;
  padding: 6px 10px max(6px, env(safe-area-inset-bottom, 0px));
  border-top: 1px solid var(--color-border);
  background: color-mix(in srgb, var(--color-bg-elevated), transparent 5%);
  backdrop-filter: blur(14px);
}
.owner-nav :deep(.el-dropdown) { display: flex; }
.owner-nav :deep(.el-dropdown) > .owner-nav-link { width: 100%; }
.owner-nav-link {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-direction: column;
  gap: 5px;
  min-height: 48px;
  min-width: 0;
  padding: 4px 2px;
  border-radius: 15px;
  white-space: nowrap;
  font-size: 12px;
  color: var(--color-text-secondary);
}
.owner-nav-link > i { font-size: 16px; }
.owner-nav-link:hover,
.owner-nav-active {
  background: color-mix(in srgb, var(--color-secondary), var(--color-bg-elevated) 85%);
  color: var(--color-text);
}
.owner-nav-active { font-weight: 700; }
.owner-dot {
  position: absolute;
  top: 6px;
  right: calc(50% - 14px);
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--color-danger);
}
.owner-content {
  width: 100%;
  padding: 17px clamp(14px, 4vw, 22px) calc(var(--owner-bottom-bar) + 88px);
}
</style>
