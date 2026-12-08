<template>
  <div
    class="mb-3 rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-card)] px-4 py-2 text-xs text-[var(--color-text-muted)]"
  >
    <i class="fa-solid fa-circle-info mr-1.5 text-[var(--color-primary)]" />
    AI 健康问答仅供养护参考，不能替代兽医诊断。紧急情况请及时就医。
  </div>

  <div class="qa-layout">
    <!-- 左：对话区（占 2/3） -->
    <div class="qa-chat min-w-0 rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] shadow-sm flex flex-col">
      <div class="flex items-center gap-2 border-b border-[var(--color-border)] px-5 py-3">
        <div class="h-9 w-9 shrink-0" aria-hidden="true">
          <CompanionAvatar type="companion" compact />
        </div>
        <div>
          <h3 class="text-sm font-semibold">通用养护问答</h3>
          <p class="text-[11px] text-[var(--color-text-muted)]">
            基于本地大模型
          </p>
        </div>
      </div>
      <div class="flex-1 min-h-0 p-3 sm:p-4">
        <ChatBox
          ref="chatRef"
          :loading="loading"
          :show-pet-type="true"
          @send="ask"
        />
      </div>
    </div>

    <!-- 右：疫苗养护建议（占 1/3） -->
    <div class="min-w-0 rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] shadow-sm p-4">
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
        <AssistantReply class="text-sm leading-relaxed text-[var(--color-text)]" :text="advice" />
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
import ChatBox from '../components/ChatBox.vue'
import AssistantReply from '../components/AssistantReply.vue'
import CompanionAvatar from '../components/CompanionAvatar.vue'

const chatRef = ref(null)
const pets = ref([])
const petId = ref(null)
const vaccineName = ref('')
const loading = ref(false)
let history = []
let previousPetType
const adviceLoading = ref(false)
const advice = ref('')

const quickQuestions = [
  '猫咪换季掉毛严重正常吗？',
  '小狗多久洗一次澡比较好？',
  '猫粮怎么选？需要看什么成分？',
  '带宠物外出要注意什么？'
]

async function ask({ question, petType: pt }) {
  if (pt !== previousPetType) history = []
  previousPetType = pt
  loading.value = true
  try {
    const res = await aiAsk({ question, pet_type: pt, history })
    if (res.ok) {
      history = [...history, { question, answer: res.answer.slice(0, 1500) }].slice(-2)
    }
    chatRef.value?.appendAi(res.answer)
  } catch (e) {
    chatRef.value?.appendAi('请求失败，请稍后再试。')
  } finally {
    loading.value = false
  }
}

function quickAsk(q) {
  chatRef.value?.send(q)
}

async function getAdvice() {
  if (!petId.value) { ElMessage.warning('先选宠物'); return }
  adviceLoading.value = true
  try {
    const res = await aiVaccineAdvice({
      pet_id: petId.value,
      vaccine_name: vaccineName.value || null
    })
    if (!res.ok) { ElMessage.warning(res.answer); return }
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

<style scoped>
.qa-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  align-items: start;
  gap: 1rem;
}

.qa-chat {
  height: clamp(18rem, calc(100dvh - 19rem), 33rem);
}

@media (min-width: 960px) {
  .qa-layout {
    grid-template-columns: minmax(0, 1fr) minmax(15rem, 0.4fr);
  }

  .qa-chat {
    height: clamp(24rem, calc(100dvh - 17rem), 44rem);
  }
}
</style>
