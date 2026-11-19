<template>
  <!-- 免责声明 banner -->
  <div
    v-if="store.isDoctor"
    class="mb-3 rounded-xl border border-[var(--color-warning)]/40 bg-[var(--color-warning)]/10 px-4 py-2.5 text-xs"
  >
    <i class="fa-solid fa-triangle-exclamation mr-1.5 text-[var(--color-warning)]" />
    <span class="font-medium text-[var(--color-text)]">AI 病历摘要助手：</span>
    <span class="text-[var(--color-text-secondary)]">输出仅作文本摘要、参考提示，<b>不具备诊断效力</b>，禁止作为确诊或用药处方依据。</span>
  </div>
  <div
    v-else
    class="mb-3 rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-card)] px-4 py-2 text-xs text-[var(--color-text-muted)]"
  >
    <i class="fa-solid fa-circle-info mr-1.5 text-[var(--color-primary)]" />
    AI 健康问答仅供养护参考，不能替代兽医诊断。紧急情况请及时就医。
  </div>

  <div class="grid grid-cols-1 lg:grid-cols-3 gap-4 h-[calc(100vh-160px)] min-h-[520px]">
    <!-- 左：对话区（占 2/3） -->
    <div class="lg:col-span-2 rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] shadow-sm overflow-hidden flex flex-col">
      <div class="flex items-center gap-2 border-b border-[var(--color-border)] px-5 py-3">
        <div class="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-[var(--color-primary)] to-[var(--color-secondary)] text-white">
          <i class="fa-solid fa-robot" />
        </div>
        <div>
          <h3 class="text-sm font-semibold">{{ store.isDoctor ? 'AI 病历摘要助手' : 'AI 养护小助手' }}</h3>
          <p class="text-[11px] text-[var(--color-text-muted)]">
            {{ store.isDoctor ? '基于病历文本自动生成结构化摘要' : '基于本地大模型，回答仅供参考' }}
          </p>
        </div>
      </div>
      <div class="flex-1 p-4 overflow-hidden">
        <ChatBox
          ref="chatRef"
          :loading="loading"
          :show-pet-type="true"
          @send="ask"
        />
      </div>
    </div>

    <!-- 右：疫苗养护建议（占 1/3） -->
    <div class="rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] shadow-sm p-5 overflow-auto">
      <h3 class="mb-3 flex items-center gap-2 text-sm font-semibold">
        <i class="fa-solid fa-syringe text-[var(--color-secondary)]" />
        疫苗与养护建议
      </h3>

      <div class="space-y-3">
        <el-select v-model="petId" placeholder="选择宠物" class="w-full" size="large">
          <el-option v-for="p in pets" :key="p.id" :label="p.name" :value="p.id" />
        </el-select>
        <el-input v-model="vaccineName" placeholder="想了解哪种疫苗？可不填" size="large" />
        <el-button
          type="primary"
          size="large"
          class="w-full"
          :loading="adviceLoading"
          :disabled="!petId"
          @click="getAdvice"
        >
          <i class="fa-solid fa-wand-magic-sparkles mr-1" />生成养护建议
        </el-button>
      </div>

      <div v-if="advice" class="mt-5 rounded-xl bg-[var(--color-secondary-light)]/30 p-4">
        <div class="flex items-center gap-1.5 mb-2 text-[var(--color-secondary-dark)] text-xs font-medium">
          <i class="fa-solid fa-circle-info" />生成结果
        </div>
        <div class="whitespace-pre-wrap text-sm leading-relaxed text-[var(--color-text)]">
          {{ advice }}
        </div>
      </div>

      <!-- 快捷提问 -->
      <div class="mt-5">
        <h4 class="text-xs text-[var(--color-text-muted)] mb-2">快捷提问</h4>
        <div class="flex flex-wrap gap-2">
          <button
            v-for="q in quickQuestions"
            :key="q"
            class="rounded-full border border-[var(--color-border)] bg-[var(--color-bg-elevated)] px-3 py-1.5 text-xs hover:border-[var(--color-primary)] hover:text-[var(--color-primary)] transition-colors"
            @click="quickAsk(q)"
          >
            {{ q }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { aiAsk, aiVaccineAdvice, getPets } from '../api'
import { useUserStore } from '../store/user'
const store = useUserStore()
import ChatBox from '../components/ChatBox.vue'

const chatRef = ref(null)
const pets = ref([])
const petId = ref(null)
const petType = ref('猫')
const vaccineName = ref('')
const loading = ref(false)
const adviceLoading = ref(false)
const advice = ref('')

const quickQuestions = [
  '猫咪换季掉毛严重正常吗？',
  '小狗多久洗一次澡比较好？',
  '猫粮怎么选？需要看什么成分？',
  '带宠物外出要注意什么？'
]

async function ask({ question, petType: pt }) {
  loading.value = true
  try {
    const res = await aiAsk({ question, pet_type: pt })
    if (!res.ok) {
      chatRef.value?.appendAi('抱歉，AI 服务暂时不可用，请检查 Ollama 是否启动。')
      return
    }
    chatRef.value?.appendAi(res.answer)
  } catch (e) {
    chatRef.value?.appendAi('请求失败，请稍后再试。')
  } finally {
    loading.value = false
  }
}

function quickAsk(q) {
  if (chatRef.value) {
    chatRef.value.question = q
    // 触发 send 的逻辑：模拟回车
    const ev = new KeyboardEvent('keydown', { key: 'Enter' })
    const input = document.querySelector('.chat-box input[type="text"]')
    input?.dispatchEvent(ev)
  }
}

async function getAdvice() {
  if (!petId.value) { ElMessage.warning('先选宠物'); return }
  adviceLoading.value = true
  try {
    const res = await aiVaccineAdvice({
      pet_id: petId.value,
      vaccine_name: vaccineName.value || null
    })
    if (!res.ok) { ElMessage.warning('AI 服务暂时不可用'); return }
    advice.value = res.answer
  } finally {
    adviceLoading.value = false
  }
}

onMounted(async () => {
  pets.value = await getPets().catch(() => [])
  if (pets.value.length) petId.value = pets.value[0].id
})
</script>
