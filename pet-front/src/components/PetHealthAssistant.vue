<template>
  <div class="pet-health-assistant">
    <!-- 头部：宠物切换 -->
    <div class="header">
      <div class="pet-selector">
        <span>选择宠物:</span>
        <el-select v-model="currentPetId" @change="onPetChange">
          <el-option
            v-for="pet in userPets"
            :key="pet.id"
            :label="pet.name"
            :value="pet.id"
          />
        </el-select>
      </div>
    </div>

    <!-- 布局：桌面端左3D右对话，手机端纵向 -->
    <div class="assistant-layout">
      <!-- 3D 头像区 -->
      <div class="avatar-section" v-if="isMobile" style="max-height: 150px">
        <Pet3DAvatar :pet-id="currentPetId" :pet-name="currentPet?.name" :pet-species="currentPet?.species" />
      </div>

      <!-- 对话区 -->
      <div class="dialog-section">
        <!-- 快捷问题卡片 -->
        <div class="quick-cards">
          <el-card
            v-for="card in quickCards"
            :key="card.id"
            class="quick-card"
            @click="askQuestion(card.question)"
          >
            <template #header>
              <div class="card-header">
                <i :class="card.icon"></i>
                <span>{{ card.title }}</span>
              </div>
            </template>
            <p>{{ card.description }}</p>
          </el-card>
        </div>

        <!-- 对话历史 -->
        <div class="chat-history" ref="chatHistoryRef">
          <div v-for="msg in chatHistory" :key="msg.id" :class="['chat-message', msg.role]">
            <div class="message-content">{{ msg.content }}</div>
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
            @keyup.enter.native="askQuestion(inputQuestion)"
          />
          <el-button type="primary" @click="askQuestion(inputQuestion)">提问</el-button>
        </div>

        <!-- 业务卡片 -->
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
      </div>

      <!-- 桌面端 3D 头像 -->
      <div class="avatar-section" v-if="!isMobile">
        <Pet3DAvatar :pet-id="currentPetId" :pet-name="currentPet?.name" :pet-species="currentPet?.species" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, nextTick, watch } from 'vue'
import { useRouter } from 'vue-router'
import Pet3DAvatar from './Pet3DAvatar.vue'

interface Pet {
  id: number
  name: string
  species: string
  owner_id: number
}

interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: Date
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
const isMobile = ref(false)

const nextReminder = ref<Reminder | null>(null)
const latestMedical = ref<Medical | null>(null)

// 快捷问题卡片
const quickCards = [
  {
    id: 1,
    icon: 'fas fa-syringe',
    title: '查疫苗',
    description: '下次什么时候打疫苗？',
    question: '下次什么时候打疫苗？',
  },
  {
    id: 2,
    icon: 'fas fa-stethoscope',
    title: '查病历',
    description: '上次医生让我注意什么？',
    question: '上次医生让我注意什么？',
  },
  {
    id: 3,
    icon: 'fas fa-clipboard-list',
    title: '记笔记',
    description: '记录今天的观察',
    question: '我想记录今天的观察',
  },
]

const currentPet = computed(() => userPets.value.find(p => p.id === currentPetId.value))

// 加载用户宠物
const loadPets = async () => {
  try {
    const res = await fetch('/api/pet/list')
    const data = await res.json()
    userPets.value = data
    if (data.length > 0) {
      currentPetId.value = data[0].id
      onPetChange()
    }
  } catch (e) {
    console.error('加载宠物失败', e)
  }
}

// 切换宠物
const onPetChange = async () => {
  chatHistory.value = []
  inputQuestion.value = ''
  await loadNextReminder()
  await loadLatestMedical()
}

// 加载下一次提醒
const loadNextReminder = async () => {
  try {
    const res = await fetch(`/api/logs/reminders/${currentPetId.value}`)
    const data = await res.json()
    nextReminder.value = data.reminders[0] || null
  } catch (e) {
    console.error('加载提醒失败', e)
  }
}

// 加载最近病历
const loadLatestMedical = async () => {
  try {
    const res = await fetch(`/api/logs/timeline/${currentPetId.value}`)
    const data = await res.json()
    const medicalRecord = data.find((item: any) => item.type === 'medical')
    if (medicalRecord) {
      latestMedical.value = {
        id: medicalRecord.id,
        diagnosis: medicalRecord.title.replace('就诊 - ', ''),
        visit_date: medicalRecord.date,
        ai_summary: medicalRecord.content,
      }
    }
  } catch (e) {
    console.error('加载病历失败', e)
  }
}

// 提问
const askQuestion = async (question: string) => {
  if (!question.trim()) return

  // 添加用户消息
  const userMsg: ChatMessage = {
    id: Date.now().toString(),
    role: 'user',
    content: question,
    timestamp: new Date(),
  }
  chatHistory.value.push(userMsg)
  inputQuestion.value = ''

  // 关键词匹配
  let answer = await handleQuestionByKeywords(question)

  // 如果没有匹配到，调用 AI
  if (!answer) {
    try {
      const res = await fetch('/api/ai/ask', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          question,
          pet_type: currentPet.value?.species || '猫',
        }),
      })
      const data = await res.json()
      answer = data.answer || '抱歉，我理解得不够好。'
    } catch (e) {
      answer = '连接 AI 服务失败，请稍后重试。'
    }
  }

  // 添加助手消息
  const assistantMsg: ChatMessage = {
    id: (Date.now() + 1).toString(),
    role: 'assistant',
    content: answer,
    timestamp: new Date(),
  }
  chatHistory.value.push(assistantMsg)

  // 滚动到底部
  await nextTick(() => {
    if (chatHistoryRef.value) {
      chatHistoryRef.value.scrollTop = chatHistoryRef.value.scrollHeight
    }
  })
}

// 关键词处理
const handleQuestionByKeywords = async (question: string): Promise<string> => {
  // 查疫苗
  if (question.includes('疫苗') || question.includes('打针') || question.includes('接种')) {
    if (nextReminder.value) {
      return `${currentPet.value?.name} 下次 ${nextReminder.value.remind_date} 需要 ${nextReminder.value.title}。`
    }
    return `档案里暂无下次接种日期，请咨询医生。`
  }

  // 查病历
  if (question.includes('病历') || question.includes('医生') || question.includes('注意')) {
    if (latestMedical.value) {
      return `上次就诊时医生诊断为：${latestMedical.value.diagnosis}。${latestMedical.value.ai_summary || ''}`
    }
    return `暂无就诊记录。`
  }

  // 记笔记
  if (question.includes('记录') || question.includes('笔记')) {
    return `我可以帮你记录观察。请告诉我：什么时候开始注意到的？出现了什么症状？有什么变化吗？`
  }

  return ''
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

// 响应式
const updateIsMobile = () => {
  isMobile.value = window.innerWidth < 768
}

onMounted(() => {
  loadPets()
  updateIsMobile()
  window.addEventListener('resize', updateIsMobile)
})
</script>

<style scoped lang="css">
.pet-health-assistant {
  width: 100%;
  max-width: 1200px;
  margin: 0 auto;
  padding: 1rem;
}

.header {
  margin-bottom: 2rem;
  border-bottom: 1px solid #e0e0e0;
  padding-bottom: 1rem;
}

.pet-selector {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.pet-selector span {
  font-weight: 600;
}

.pet-selector :deep(.el-select) {
  width: 200px;
}

.assistant-layout {
  display: grid;
  grid-template-columns: 1fr 2fr 1fr;
  gap: 2rem;
  align-items: start;
}

.avatar-section {
  position: sticky;
  top: 2rem;
}

.dialog-section {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.quick-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 1rem;
}

.quick-card {
  cursor: pointer;
  transition: all 0.3s;
}

.quick-card:hover {
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
  transform: translateY(-4px);
}

.quick-card :deep(.card-header) {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.quick-card p {
  margin: 0;
  font-size: 12px;
  color: #666;
}

.chat-history {
  max-height: 400px;
  overflow-y: auto;
  padding: 1rem;
  background: #f9f9f9;
  border-radius: 8px;
}

.chat-message {
  margin-bottom: 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.chat-message.user {
  align-items: flex-end;
}

.chat-message.assistant {
  align-items: flex-start;
}

.message-content {
  max-width: 80%;
  padding: 0.75rem 1rem;
  border-radius: 8px;
  word-wrap: break-word;
}

.chat-message.user .message-content {
  background: #409eff;
  color: white;
}

.chat-message.assistant .message-content {
  background: white;
  border: 1px solid #e0e0e0;
}

.message-time {
  font-size: 12px;
  color: #999;
}

.input-area {
  display: flex;
  gap: 0.5rem;
}

.input-area :deep(.el-textarea) {
  flex: 1;
}

.input-area :deep(.el-button) {
  align-self: flex-end;
}

.business-cards {
  display: grid;
  gap: 1rem;
}

.business-card {
  border-left: 4px solid #409eff;
}

.business-card :deep(.card-header) {
  display: flex;
  align-items: center;
  gap: 0.5rem;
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

@media (max-width: 768px) {
  .assistant-layout {
    grid-template-columns: 1fr;
  }

  .avatar-section {
    position: relative;
    top: auto;
    max-height: 120px;
  }

  .quick-cards {
    grid-template-columns: 1fr;
  }

  .message-content {
    max-width: 100%;
  }
}
</style>
