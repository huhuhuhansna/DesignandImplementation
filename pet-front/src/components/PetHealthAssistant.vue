<template>
  <div class="pet-health-assistant">
    <!-- 头部：宠物切换 -->
    <div class="header">
      <div class="pet-selector">
        <span>选择宠物</span>
        <el-select v-model="currentPetId" aria-label="选择宠物" @change="onPetChange">
          <el-option
            v-for="pet in userPets"
            :key="pet.id"
            :label="pet.name"
            :value="pet.id"
          />
        </el-select>
      </div>
    </div>

    <div class="assistant-layout">
      <!-- 对话区 -->
      <div class="dialog-section">
        <!-- 快捷问题卡片 -->
        <div class="quick-cards">
          <button
            v-for="card in quickCards"
            :key="card.id"
            type="button"
            class="quick-card"
            :disabled="!currentPetId || asking"
            @click="askQuestion(card.question)"
          >
            <i :class="card.icon" aria-hidden="true"></i>
            <span>{{ card.title }}</span>
          </button>
        </div>

        <p v-if="loadError" role="status">{{ loadError }}</p>

        <!-- 对话历史 -->
        <div v-if="chatHistory.length" class="chat-history" ref="chatHistoryRef">
          <div v-for="msg in chatHistory" :key="msg.id" :class="['chat-message', msg.role]">
            <div class="message-content">
              <AssistantReply v-if="msg.role === 'assistant'" :text="msg.content" />
              <template v-else>{{ msg.content }}</template>
            </div>
            <el-button v-for="link in msg.links" :key="link.path" link type="primary"
              @click="router.push({ path: link.path, query: link.query })">{{ link.label }}</el-button>
            <div class="message-time">{{ formatTime(msg.timestamp) }}</div>
          </div>
        </div>

        <!-- 输入区 -->
        <div class="input-area">
          <el-input
            v-model="inputQuestion"
            type="textarea"
            :rows="2"
            placeholder="问一个问题，比如：下次什么时候打疫苗？"
            aria-label="宠物档案问题"
            maxlength="500"
            @keydown.enter.exact.prevent="askQuestion(inputQuestion)"
          />
          <el-button type="primary" :loading="asking" :disabled="!currentPetId" @click="askQuestion(inputQuestion)">提问</el-button>
        </div>

      </div>

      <aside class="assistant-sidebar">
        <div class="business-cards">
          <!-- 下一次提醒 -->
          <el-card class="business-card" v-if="nextReminder">
            <template #header>
              <i class="fas fa-calendar-alt"></i> 下一次提醒
            </template>
            <div class="reminder-content">
              <p><strong>{{ nextReminder.title }}</strong></p>
              <p>{{ nextReminder.remind_date }}</p>
              <p>{{ nextReminder.content }}</p>
              <el-button link type="primary" @click="goToReminders">查看提醒</el-button>
            </div>
          </el-card>

          <!-- 最近病历 -->
          <el-card class="business-card" v-if="latestMedical">
            <template #header>
              <i class="fas fa-file-medical"></i> 最近就诊
            </template>
            <div class="medical-content">
              <p><strong>{{ latestMedical.diagnosis }}</strong></p>
              <p>{{ latestMedical.visit_date }}</p>
              <p v-if="latestMedical.ai_summary">{{ latestMedical.ai_summary }}</p>
              <el-button link type="primary" @click="goToMedical">查看原病历</el-button>
            </div>
          </el-card>
        </div>
        <CompanionAvatar class="avatar-section"
          type="companion"
          :species="currentPet?.species"
          :pet-name="currentPet?.name"
          v-model:companion-kind="assistantKind"
        />
      </aside>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { getPets, getMedicals } from '../api'
import request from '../api/request'
import CompanionAvatar from './CompanionAvatar.vue'
import AssistantReply from './AssistantReply.vue'

// 小助手形象：cat / dog / other（默认 other）
const assistantKind = ref('')

interface Pet {
  id: number
  name: string
  species: string
  photo?: string
}

interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: Date
  links?: { label: string; path: string; query: Record<string, string> }[]
}

interface Reminder {
  id: number
  title: string
  content: string
  remind_date: string
  source: string
}

interface Medical {
  id: number
  diagnosis: string
  visit_date: string
  ai_summary?: string
}

const router = useRouter()

// 状态
const currentPetId = ref<number>(0)
const userPets = ref<Pet[]>([])
const inputQuestion = ref('')
const chatHistory = ref<ChatMessage[]>([])
const chatHistoryRef = ref<HTMLElement>()
const asking = ref(false)
const loadError = ref('')
let selectionVersion = 0
let history: { question: string; answer: string }[] = []

const nextReminder = ref<Reminder | null>(null)
const latestMedical = ref<Medical | null>(null)

// 快捷问题卡片
const quickCards = [
  {
    id: 1,
    icon: 'fas fa-syringe',
    title: '查疫苗',
    question: '下次什么时候打疫苗？',
  },
  {
    id: 2,
    icon: 'fas fa-stethoscope',
    title: '查病历',
    question: '上次就诊时医生怎么说？',
  },
  {
    id: 3,
    icon: 'fas fa-clipboard-list',
    title: '查护理',
    question: '今天有什么护理任务？',
  },
]

const currentPet = computed(() => userPets.value.find(p => p.id === currentPetId.value))

const loadPets = async () => {
  try {
    userPets.value = await getPets()
    if (!userPets.value.length) {
      loadError.value = '请先在我的宠物中新建档案。'
      return
    }
    currentPetId.value = userPets.value[0].id
    await onPetChange()
  } catch {
    loadError.value = '宠物列表加载失败，请刷新后重试。'
  }
}

const onPetChange = async () => {
  assistantKind.value = ''
  const version = ++selectionVersion
  const petId = currentPetId.value
  chatHistory.value = []
  history = []
  inputQuestion.value = ''
  nextReminder.value = null
  latestMedical.value = null
  asking.value = false
  loadError.value = ''

  const [reminders, medicals] = await Promise.allSettled([
    request.get(`/api/logs/reminders/${petId}`),
    getMedicals(petId),
  ])
  if (version !== selectionVersion) return
  if (reminders.status === 'fulfilled') nextReminder.value = reminders.value.reminders[0] ?? null
  if (medicals.status === 'fulfilled') latestMedical.value = medicals.value[0] ?? null
  if (reminders.status === 'rejected' || medicals.status === 'rejected') {
    loadError.value = '部分档案加载失败，请重新选择宠物后重试。'
  }
}

const askQuestion = async (input: string) => {
  const question = input.trim()
  if (!question || !currentPetId.value || asking.value) return

  const version = selectionVersion
  const id = String(chatHistory.value.length)
  chatHistory.value.push({ id, role: 'user', content: question, timestamp: new Date() })
  inputQuestion.value = ''
  asking.value = true

  const addReply = (content: string, links?: ChatMessage['links']) => {
    if (version !== selectionVersion) return
    chatHistory.value.push({ id: `${id}-reply`, role: 'assistant', content, links, timestamp: new Date() })
  }
  try {
    const result = await request.post('/api/ai/companion', {
      pet_id: currentPetId.value,
      question,
      history,
    }, { silentError: true })
    if (version === selectionVersion && (result.source === 'model' || result.source === 'guide')) {
      history = [...history, { question, answer: result.answer.slice(0, 1500) }].slice(-2)
    }
    addReply(result.answer, result.links)
  } catch (error) {
    const detail = error?.response?.data?.detail
    addReply(typeof detail === 'string' ? detail : '问答请求失败，请稍后重试。')
  } finally {
    if (version === selectionVersion) asking.value = false
  }

  await nextTick()
  if (version === selectionVersion && chatHistoryRef.value) {
    chatHistoryRef.value.scrollTop = chatHistoryRef.value.scrollHeight
  }
}

// 导航
const goToReminders = () => router.push('/reminder')
const goToMedical = () => router.push('/medical')

// 格式化时间
const formatTime = (date: Date) => {
  const hours = date.getHours().toString().padStart(2, '0')
  const minutes = date.getMinutes().toString().padStart(2, '0')
  return `${hours}:${minutes}`
}

onMounted(loadPets)
</script>

<style scoped lang="css">
.header {
  margin-bottom: 1rem;
  border-bottom: 1px solid var(--color-border);
  padding-bottom: 1rem;
}

.pet-selector {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.pet-selector span {
  font-weight: 600;
  flex-shrink: 0;
}

.pet-selector :deep(.el-select) {
  width: min(100%, 16rem);
  min-width: 0;
}

.assistant-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1rem;
  align-items: start;
}

.avatar-section {
  width: min(10rem, 100%);
  justify-self: center;
}

.assistant-sidebar,
.dialog-section {
  display: grid;
  gap: 0.875rem;
  min-width: 0;
}

.quick-cards {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.5rem;
}

.quick-card {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.3rem;
  min-height: 2.75rem;
  padding: 0.4rem;
  border: 1px solid var(--color-border);
  border-radius: 0.75rem;
  background: var(--color-bg-card);
  font-size: 0.875rem;
  cursor: pointer;
}

.quick-card:not(:disabled):hover {
  border-color: var(--color-primary);
}

.quick-card:disabled {
  cursor: default;
  opacity: 0.55;
}

.chat-history {
  max-height: clamp(16rem, 44dvh, 30rem);
  overflow-y: auto;
  padding: 0.75rem;
  background: var(--color-bg-elevated);
  border-radius: 0.75rem;
}

.chat-message {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.chat-message + .chat-message {
  margin-top: 0.875rem;
}

.chat-message.user {
  align-items: flex-end;
}

.chat-message.assistant {
  align-items: flex-start;
}

.message-content {
  max-width: 100%;
  padding: 0.75rem 1rem;
  border-radius: 8px;
  overflow-wrap: anywhere;
}

.chat-message.user .message-content {
  max-width: 85%;
  background: var(--color-primary);
  color: white;
}

.chat-message.assistant .message-content {
  background: var(--color-bg-card);
  border: 1px solid var(--color-border);
}

.message-time {
  font-size: 12px;
  color: var(--color-text-muted);
}

.input-area {
  display: flex;
  gap: 0.5rem;
}

.input-area :deep(.el-textarea) {
  flex: 1;
  min-width: 0;
}

.input-area :deep(.el-button) {
  align-self: flex-end;
  flex-shrink: 0;
}

.business-cards {
  display: grid;
  gap: 1rem;
}

.business-card {
  min-width: 0;
  border-left: 3px solid var(--color-primary);
  overflow-wrap: anywhere;
}

.reminder-content,
.medical-content {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.reminder-content p,
.medical-content p {
  margin: 0;
  font-size: 14px;
}

@media (min-width: 960px) {
  .assistant-layout {
    grid-template-columns: minmax(0, 1fr) minmax(15rem, 0.4fr);
  }

  .assistant-sidebar {
    grid-column: 2;
  }
}
</style>
