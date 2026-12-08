import { createRouter, createWebHistory } from 'vue-router'

/*
  路由 meta 说明：
    title     默认标题（角色专属标题在 Layout 里按 user.role 动态映射）
    roles     允许访问的角色列表，不写代表所有登录用户可访问
    menu      是否在侧边栏菜单显示（Layout 会按 roles 再过滤一次）
    icon      Font Awesome 图标 class，供菜单使用
    rolesMap  可选：角色专属标题 { owner: '...', doctor: '...', admin: '...' }
*/
const routes = [
  { path: '/login', component: () => import('../views/Login.vue') },
  {
    path: '/',
    component: () => import('../views/Layout.vue'),
    redirect: '/dashboard',
    children: [
      // ===== 仪表盘（三个角色各用自己的组件）=====
      {
        path: 'dashboard',
        component: () => import('../views/Dashboard.vue'),
        meta: {
          title: '首页',
          menu: true,
          icon: 'fa-solid fa-chart-pie',
          rolesMap: { owner: '小窝', doctor: '接诊工作台', admin: '运营总览' }
        }
      },

      // ===== 宠物档案 =====
      {
        path: 'pets',
        component: () => import('../views/PetList.vue'),
        meta: {
          title: '宠物档案',
          menu: true,
          icon: 'fa-solid fa-paw',
          rolesMap: { owner: '我的宠物', doctor: '接诊客户', admin: '宠物档案管理' }
        }
      },
      {
        path: 'pets/:id',
        component: () => import('../views/PetList.vue'),
        meta: { title: '宠物详情', menu: false }
      },
      {
        path: 'care',
        component: () => import('../views/Care.vue'),
        meta: {
          title: '成长与诊后管理', menu: true, icon: 'fa-solid fa-heart-pulse',
          rolesMap: { owner: '健康日记' }
        }
      },

      // ===== 疫苗/驱虫 =====
      {
        path: 'vaccine',
        component: () => import('../views/Vaccine.vue'),
        meta: {
          title: '疫苗/驱虫',
          menu: true,
          icon: 'fa-solid fa-syringe',
          rolesMap: { owner: '疫苗/驱虫记录', doctor: '开具疫苗/驱虫', admin: '疫苗记录管理' }
        }
      },

      // ===== 病历 =====
      {
        path: 'medical',
        component: () => import('../views/Medical.vue'),
        meta: {
          title: '健康病历',
          menu: true,
          icon: 'fa-solid fa-stethoscope',
          rolesMap: { owner: '健康病历查看', doctor: '病历录入/编辑', admin: '病历管理' }
        }
      },

      // ===== 提醒中心 =====
      {
        path: 'reminder',
        component: () => import('../views/Reminder.vue'),
        meta: {
          title: '提醒中心',
          menu: true,
          icon: 'fa-solid fa-bell',
          rolesMap: { owner: '小提醒', doctor: '今日待办', admin: '全站提醒' }
        }
      },

      // ===== 主人端宠物 AI 健康助手=====
      {
        path: 'assistant',
        component: () => import('../views/PetAssistant.vue'),
        meta: {
          title: '宠物 AI 健康助手',
          menu: true,
          icon: 'fa-solid fa-brain',
          roles: ['owner'],
        }
      },

      // ===== 医生端病历摘要 =====
      {
        path: 'ai',
        component: () => import('../views/Medical.vue'),
        meta: {
          title: 'AI 病历摘要助手',
          menu: true,
          icon: 'fa-solid fa-comments',
          roles: ['doctor'],
        }
      },

      // ===== 公告 =====
      {
        path: 'notice',
        component: () => import('../views/Notice.vue'),
        meta: {
          title: '公告通知',
          menu: true,
          icon: 'fa-solid fa-bullhorn'
        }
      },

      // ===== 个人中心 =====
      {
        path: 'profile',
        component: () => import('../views/Profile.vue'),
        meta: { title: '个人中心', menu: false }
      },

      // ===== Admin 专属 =====
      {
        path: 'users',
        component: () => import('../views/UserManage.vue'),
        meta: {
          title: '账号管理',
          menu: true,
          icon: 'fa-solid fa-users-gear',
          roles: ['admin']
        }
      },
      {
        path: 'logs',
        component: () => import('../views/OperationLog.vue'),
        meta: {
          title: '操作日志',
          menu: true,
          icon: 'fa-solid fa-history',
          roles: ['admin']
        }
      }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior() {
    return { top: 0 }
  }
})

// ========== 全局守卫 ==========
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')

  // 未登录一律回登录页
  if (to.path !== '/login' && !token) {
    next({ path: '/login', query: { redirect: to.fullPath } })
    return
  }

  // 带 roles 元信息的页面做角色校验
  if (to.meta?.roles && to.meta.roles.length) {
    let user = null
    try {
      user = JSON.parse(localStorage.getItem('user') || 'null')
    } catch {
      user = null
    }
    if (to.path === '/ai' && user?.role === 'owner') {
      next('/assistant')
      return
    }
    if (!user || !to.meta.roles.includes(user.role)) {
      next('/dashboard')
      return
    }
  }

  next()
})

export default router
