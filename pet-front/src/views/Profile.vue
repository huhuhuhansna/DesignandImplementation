<template>
  <div class="grid grid-cols-1 lg:grid-cols-2 gap-5">
    <!-- 个人资料 -->
    <div class="rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-6 shadow-sm">
      <h3 class="mb-5 flex items-center gap-2 text-base font-semibold">
        <i class="fa-solid fa-user text-[var(--color-primary)]" />个人资料
      </h3>
      <el-form :model="profile" label-position="top">
        <div class="grid grid-cols-2 gap-4">
          <el-form-item label="用户名">
            <el-input :model-value="store.user?.username" disabled size="large" />
          </el-form-item>
          <el-form-item label="角色">
            <div class="flex h-10 items-center">
              <el-tag :type="roleTag" effect="light">{{ roleName }}</el-tag>
            </div>
          </el-form-item>
        </div>
        <el-form-item label="姓名">
          <el-input v-model="profile.real_name" size="large" placeholder="你的真实姓名" />
        </el-form-item>
        <el-form-item label="手机号">
          <el-input v-model="profile.phone" size="large" placeholder="11 位手机号" />
        </el-form-item>
        <el-button type="primary" size="large" class="w-full" @click="saveProfile">
          <i class="fa-solid fa-check mr-1" />保存资料
        </el-button>
      </el-form>
    </div>

    <!-- 修改密码 -->
    <div class="rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-6 shadow-sm">
      <h3 class="mb-5 flex items-center gap-2 text-base font-semibold">
        <i class="fa-solid fa-key text-[var(--color-secondary)]" />修改密码
      </h3>
      <el-form :model="pwd" label-position="top">
        <el-form-item label="原密码">
          <el-input v-model="pwd.old_password" type="password" show-password size="large" />
        </el-form-item>
        <el-form-item label="新密码">
          <el-input v-model="pwd.new_password" type="password" show-password size="large" placeholder="至少 6 位" />
        </el-form-item>
        <el-form-item label="确认新密码">
          <el-input v-model="pwd.confirm" type="password" show-password size="large" />
        </el-form-item>
        <el-button type="warning" size="large" class="w-full" @click="savePwd">
          <i class="fa-solid fa-lock mr-1" />修改密码
        </el-button>
        <p class="mt-3 text-xs text-[var(--color-text-muted)] text-center">
          修改成功后需要重新登录
        </p>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { changePassword, getMe, updateProfile } from '../api'
import { useUserStore } from '../store/user'

const router = useRouter()
const store = useUserStore()

const profile = reactive({ real_name: '', phone: '' })
const pwd = reactive({ old_password: '', new_password: '', confirm: '' })

const roleName = computed(() => ({ owner: '宠物主人', doctor: '宠物医生', admin: '系统管理员' })[store.user?.role] || '未知')
const roleTag = computed(() => ({ owner: 'info', doctor: 'success', admin: 'danger' }[store.user?.role]))

async function saveProfile() {
  await updateProfile({ real_name: profile.real_name, phone: profile.phone })
  store.setUser({ real_name: profile.real_name, phone: profile.phone })
  ElMessage.success('资料已保存')
}

async function savePwd() {
  if (!pwd.old_password || !pwd.new_password) { ElMessage.warning('密码不能为空'); return }
  if (pwd.new_password.length < 6) { ElMessage.warning('新密码至少 6 位'); return }
  if (pwd.new_password !== pwd.confirm) { ElMessage.warning('两次输入的新密码不一致'); return }
  await changePassword({ old_password: pwd.old_password, new_password: pwd.new_password })
  ElMessage.success('密码已修改，请重新登录')
  store.logout()
  router.push('/login')
}

onMounted(async () => {
  const me = await getMe()
  profile.real_name = me.real_name || ''
  profile.phone = me.phone || ''
  store.setUser({ real_name: me.real_name, phone: me.phone })
})
</script>
