<template>
  <div class="companion" :class="{ 'companion-open': open }" :style="{ '--keyboard-inset': `${keyboardInset}px` }">
    <div class="companion-perch">
      <div class="companion-portrait" aria-hidden="true">
        <Pet3DAvatar
          v-if="pet"
          :key="pet.id"
          ref="avatar"
          :pet-id="pet.id"
          :pet-name="pet.name"
          :pet-species="pet.species"
          :pet-photo="pet.photo || ''"
          compact
        />
        <span v-else class="portrait-placeholder"><i class="fa-solid fa-paw" /></span>
      </div>
      <button
        v-if="!open"
        ref="launcher"
        type="button"
        class="companion-trigger"
        aria-label="打开宠物 AI 助手"
        aria-haspopup="dialog"
        :aria-expanded="open"
        @click="showCompanion"
      ><span>问问我</span></button>
    </div>

    <section
      v-if="open"
      id="pet-companion-dialog"
      class="companion-panel"
      role="dialog"
      aria-labelledby="pet-companion-title"
      @keydown.esc.stop="closeCompanion()"
    >
      <header class="companion-header">
        <div class="companion-heading">
          <h2 id="pet-companion-title" ref="title" tabindex="-1">宠物 AI 助手</h2>
          <label v-if="pets.length > 1" class="companion-select">
            <span class="sr-only">选择要询问的宠物</span>
            <select v-model="selectedPetId" @change="rememberPet">
              <option v-for="option in pets" :key="option.id" :value="option.id">{{ option.name }}</option>
            </select>
          </label>
          <p v-else-if="pet" class="companion-pet-name">{{ pet.name }}</p>
        </div>
        <button type="button" class="companion-dismiss" aria-label="收起宠物助手" @click="closeCompanion()">
          <i class="fa-solid fa-xmark" aria-hidden="true" />
        </button>
      </header>

      <div v-if="petsLoading" class="companion-empty" role="status">正在找你的小伙伴…</div>
      <div v-else-if="petsFailed" class="companion-empty" role="status">
        <p>暂时打不开宠物档案。</p>
        <button type="button" class="companion-chip" @click="refreshPets">重新加载</button>
      </div>
      <div v-else-if="!pet" class="companion-empty">
        <p>先添加一只宠物，就能用它的形象陪你聊天。</p>
        <router-link class="companion-chip" to="/pets?add=1" @click="closeCompanion(false)">添加宠物</router-link>
      </div>

      <template v-else>
        <div ref="transcript" class="companion-transcript" role="log" aria-label="宠物助手对话">
          <p v-if="!turns.length" class="companion-bubble companion-answer">
            你好，我是{{ pet.name }}的小助手。可以查体重、疫苗和照护安排，也可以问日常养护问题。
          </p>
          <div v-for="turn in turns" :key="turn.id" class="companion-turn">
            <p class="companion-bubble companion-question"><span class="sr-only">你：</span>{{ turn.question }}</p>
            <div class="companion-bubble companion-answer">
              <span class="sr-only">助手：</span>
              <p v-if="turn.state === 'pending'" class="companion-muted">正在想…</p>
              <p v-else-if="turn.state === 'failed'" class="companion-muted">
                <span>刚才没连上助手。</span>
                <button type="button" class="companion-answer-link" :disabled="waiting" @click="answerTurn(turn, pet.id)">重试</button>
              </p>
              <template v-else>
                <p>{{ turn.answer }}</p>
                <small v-if="sourceLabels[turn.source]" class="companion-source">{{ sourceLabels[turn.source] }}</small>
                <div v-if="turn.links.length" class="companion-links">
                  <router-link
                    v-for="link in turn.links"
                    :key="`${link.path}:${link.label}`"
                    :to="{ path: link.path, query: link.query }"
                    class="companion-answer-link"
                    @click="closeCompanion(false)"
                  >{{ link.label }} <i class="fa-solid fa-arrow-right" aria-hidden="true" /></router-link>
                </div>
              </template>
            </div>
          </div>
        </div>

        <div class="companion-composer">
          <div class="companion-prompts" aria-label="快捷问题">
            <button
              v-for="prompt in prompts"
              :key="prompt.intent"
              type="button"
              class="companion-chip"
              :disabled="waiting"
              @click="ask(prompt.question, prompt.intent)"
            >{{ prompt.label }}</button>
          </div>
          <form class="companion-form" @submit.prevent="sendDraft">
            <label class="sr-only" for="pet-companion-question">输入想问的问题</label>
            <input
              id="pet-companion-question"
              v-model="draft"
              type="text"
              maxlength="500"
              autocomplete="off"
              enterkeyhint="send"
              placeholder="问问它的日常照护…"
              @focus="updateKeyboardInset"
              @blur="keyboardInset = 0"
            />
            <button type="submit" class="companion-send" :disabled="!draft.trim() || waiting">发送</button>
          </form>
        </div>
      </template>
    </section>
  </div>
</template>

<script setup>
import { computed, defineAsyncComponent, h, nextTick, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { getPets } from '../api'
import request from '../api/request'

const props = defineProps({ ownerId: { type: Number, required: true } })
const PlaceholderAvatar = { render: () => h('span', { class: 'portrait-placeholder' }, h('i', { class: 'fa-solid fa-paw' })) }
const Pet3DAvatar = defineAsyncComponent({
  loader: () => import('./Pet3DAvatar.vue'),
  loadingComponent: PlaceholderAvatar,
  errorComponent: PlaceholderAvatar,
  delay: 0
})
const route = useRoute()
const petStorageKey = `pet-companion:${props.ownerId}`
const open = ref(false)
const pets = ref([])
const petsLoading = ref(false)
const petsFailed = ref(false)
const selectedPetId = ref(loadRememberedPet())
const pet = computed(() => pets.value.find(item => item.id === selectedPetId.value))
const title = ref(null)
const launcher = ref(null)
const avatar = ref(null)
const transcript = ref(null)
const draft = ref('')
const keyboardInset = ref(0)
const conversations = reactive(new Map())
const turns = computed(() => conversations.get(selectedPetId.value) || [])
const waiting = computed(() => turns.value.some(turn => turn.state === 'pending'))
let nextTurnId = 1

const prompts = [
  { intent: 'weight', label: '最近体重', question: '最近一次称重是多少？' },
  { intent: 'care', label: '照护安排', question: '今天有什么照护任务？' },
  { intent: 'vaccine', label: '打疫苗', question: '下次什么时候打疫苗？' },
  { intent: 'visit', label: '最近就诊', question: '最近一次就诊记录是什么？' },
  { intent: 'reminders', label: '小提醒', question: '我有哪些待看的提醒？' },
  { intent: 'outing', label: '出门看看', question: '哪里能看今天是否适合外出？' }
]
const sourceLabels = { records: '来自宠物档案', guide: '日常照护建议', model: 'AI 回答 · 仅供参考' }
const allowedPaths = new Set(['/care', '/dashboard', '/medical', '/vaccine', '/reminder', '/pets'])

function loadRememberedPet() {
  try {
    return Number(localStorage.getItem(petStorageKey)) || null
  } catch {
    return null
  }
}

function rememberPet() {
  try {
    localStorage.setItem(petStorageKey, String(selectedPetId.value))
  } catch { /* 存储不可用时仍可继续聊天 */ }
}

function selectPetFromPage() {
  const matchingId = route.path === '/care' ? Number(route.query.pet) : Number(route.params.id)
  if (pets.value.some(item => item.id === matchingId)) selectedPetId.value = matchingId
}

async function refreshPets() {
  if (petsLoading.value) return
  petsLoading.value = true
  petsFailed.value = false
  try {
    pets.value = await getPets()
    selectPetFromPage()
    if (!pet.value) selectedPetId.value = pets.value[0]?.id ?? null
  } catch {
    petsFailed.value = true
  } finally {
    petsLoading.value = false
  }
}

async function showCompanion() {
  if (open.value) return
  open.value = true
  if (!pets.value.length || petsFailed.value) refreshPets()
  avatar.value?.playAnimation?.('greet')
  await nextTick()
  title.value?.focus({ preventScroll: true })
  scrollToNewest()
}

async function closeCompanion(returnFocus = true) {
  open.value = false
  keyboardInset.value = 0
  if (!returnFocus) return
  await nextTick()
  launcher.value?.focus({ preventScroll: true })
}

function scrollToNewest() {
  if (transcript.value) transcript.value.scrollTop = transcript.value.scrollHeight
}

// iOS 和部分 WebView 打开键盘后只缩小视口，不移动固定定位的聊天框。
function updateKeyboardInset() {
  const viewport = window.visualViewport
  if (!viewport || viewport.scale > 1.01 || document.activeElement?.id !== 'pet-companion-question') return
  keyboardInset.value = Math.max(0, window.innerHeight - viewport.height - viewport.offsetTop)
  nextTick(scrollToNewest)
}

async function answerTurn(turn, petId) {
  turn.state = 'pending'
  try {
    const response = await request.post('/api/ai/companion', {
      pet_id: petId,
      question: turn.question,
      ...(turn.intent && { intent: turn.intent })
    }, { timeout: 30000 })
    turn.answer = response.answer
    turn.source = response.source
    turn.links = (response.links || []).filter(link => allowedPaths.has(link.path))
    turn.state = 'answered'
    if (selectedPetId.value === petId) avatar.value?.playAnimation?.('tilt')
  } catch {
    turn.state = 'failed'
  }
  if (selectedPetId.value === petId) {
    await nextTick()
    scrollToNewest()
  }
}

function ask(question, intent) {
  const petId = selectedPetId.value
  if (!pet.value || !question.trim() || waiting.value) return
  if (!conversations.has(petId)) conversations.set(petId, [])
  const chat = conversations.get(petId)
  const turn = reactive({ id: nextTurnId++, question: question.trim(), intent, state: 'pending', links: [] })
  chat.push(turn)
  if (chat.length > 15) chat.shift()
  answerTurn(turn, petId)
  nextTick(scrollToNewest)
}

function sendDraft() {
  if (!draft.value.trim() || waiting.value) return
  ask(draft.value)
  draft.value = ''
}

watch(selectedPetId, () => {
  draft.value = ''
  nextTick(scrollToNewest)
})

watch(() => route.fullPath, () => {
  selectPetFromPage()
  if (route.path === '/assistant') showCompanion()
  else closeCompanion(false)
  if (route.path.startsWith('/pets')) refreshPets()
})

onMounted(() => {
  window.addEventListener('pet-companion:open', showCompanion)
  window.visualViewport?.addEventListener('resize', updateKeyboardInset)
  window.visualViewport?.addEventListener('scroll', updateKeyboardInset)
  refreshPets()
  if (route.path === '/assistant') showCompanion()
})
onUnmounted(() => {
  window.removeEventListener('pet-companion:open', showCompanion)
  window.visualViewport?.removeEventListener('resize', updateKeyboardInset)
  window.visualViewport?.removeEventListener('scroll', updateKeyboardInset)
})
</script>

<style scoped>
.companion {
  --companion-edge: max(12px, env(safe-area-inset-right, 0px));
  --companion-bottom: calc(var(--owner-bottom-bar) + 9px);
  position: fixed;
  right: max(var(--companion-edge), calc((100% - var(--owner-shell-width)) / 2 + 12px));
  bottom: var(--companion-bottom);
  z-index: 45;
  color: var(--color-text);
}
.companion-open { --companion-bottom: max(calc(var(--owner-bottom-bar) + 9px), calc(var(--keyboard-inset) + 8px)); }
.companion-perch {
  position: relative;
  width: 74px;
  height: 74px;
  isolation: isolate;
}
.companion-portrait {
  height: 100%;
  border-radius: 50%;
  color: #375a46;
  background: radial-gradient(ellipse at center, color-mix(in srgb, var(--color-secondary-light) 65%, transparent), transparent 74%);
  pointer-events: none;
}
.portrait-placeholder { display: grid; height: 100%; place-items: center; font-size: 28px; }
.companion-trigger {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: end;
  justify-content: center;
  padding-bottom: 2px;
  border-radius: 26px;
  cursor: pointer;
}
.companion-trigger span {
  padding: 3px 8px;
  border: 1px solid var(--color-border);
  border-radius: 999px;
  color: var(--color-text);
  background: var(--color-bg-elevated);
  box-shadow: 0 2px 8px rgb(36 60 47 / 14%);
  font-size: 11px;
  font-weight: 700;
}
.companion-open .companion-perch {
  position: absolute;
  z-index: 1;
  top: 8px;
  left: 9px;
  width: 60px;
  height: 60px;
  pointer-events: none;
}
.companion-panel {
  display: flex;
  flex-direction: column;
  width: min(422px, calc(100vw - 24px - env(safe-area-inset-right, 0px) - env(safe-area-inset-left, 0px)));
  max-height: min(572px, calc(100dvh - var(--companion-bottom) - 12px));
  overflow: auto;
  border: 1px solid var(--color-border);
  border-radius: 24px;
  background: var(--color-bg-card);
  box-shadow: 0 18px 52px rgb(22 37 26 / 19%);
}
.companion-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex: 0 0 auto;
  gap: 6px;
  min-height: 74px;
  padding: 8px 10px 8px 72px;
  border-bottom: 1px solid var(--color-border);
  background: color-mix(in srgb, var(--color-secondary) 12%, var(--color-bg-card));
}
.companion-heading { min-width: 0; }
.companion-heading h2 { font-size: 16px; font-weight: 750; line-height: 22px; }
.companion-heading h2:focus { outline: none; }
.companion-pet-name { overflow-wrap: anywhere; font-size: 13px; color: var(--color-text-secondary); }
.companion-select select {
  width: min(100%, 16rem);
  min-height: 38px;
  padding: 2px 5px;
  margin-left: -5px;
  border-radius: 7px;
  color: var(--color-text-secondary);
  font-size: 14px;
}
.companion-select option { background: var(--color-bg-card); }
.companion-dismiss {
  display: grid;
  place-items: center;
  flex: 0 0 44px;
  min-height: 44px;
  border-radius: 50%;
  font-size: 17px;
  cursor: pointer;
}
.companion-dismiss:hover { background: var(--color-bg-card); }
.companion-transcript {
  display: flex;
  flex: 1 1 auto;
  flex-direction: column;
  min-height: min(130px, 25dvh);
  overflow: auto;
  overscroll-behavior: contain;
  gap: 12px;
  padding: 14px;
}
.companion-empty { display: grid; justify-items: start; gap: 9px; padding: 16px; font-size: 14px; }
.companion-turn { display: flex; flex-direction: column; align-items: flex-start; gap: 8px; }
.companion-bubble {
  padding: 10px 12px;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
  border-radius: 15px;
  font-size: 14px;
  line-height: 1.5;
}
.companion-answer { background: color-mix(in srgb, var(--color-secondary) 9%, var(--color-bg)); }
.companion-question {
  align-self: flex-end;
  max-width: 90%;
  background: color-mix(in srgb, var(--color-primary) 17%, var(--color-bg-card));
}
.companion-muted, .companion-source { color: var(--color-text-secondary); }
.companion-source { display: block; margin-top: 7px; font-size: 12px; }
.companion-links { display: flex; flex-wrap: wrap; gap: 5px 12px; margin-top: 4px; }
.companion-answer-link { padding-block: 4px; text-decoration: underline; text-underline-offset: 3px; font-weight: 650; cursor: pointer; }
.companion-muted .companion-answer-link { margin-inline-start: 6px; }
.companion-composer { flex: 0 0 auto; padding: 8px 12px 12px; border-top: 1px solid var(--color-border); }
.companion-prompts { display: flex; gap: 6px; overflow-x: auto; padding: 3px 2px 7px; scrollbar-width: thin; }
.companion-chip {
  display: inline-flex;
  flex: 0 0 auto;
  align-items: center;
  min-height: 34px;
  padding: 4px 9px;
  border: 1px solid var(--color-border);
  border-radius: 999px;
  background: var(--color-bg-elevated);
  font-size: 12px;
  cursor: pointer;
}
.companion-form { display: flex; gap: 7px; }
.companion-form input {
  width: 100%;
  min-width: 0;
  min-height: 44px;
  padding: 9px 12px;
  border: 1px solid var(--color-border);
  border-radius: 15px;
  background: var(--color-bg-elevated);
  font-size: 16px;
}
.companion-send {
  min-width: 55px;
  min-height: 44px;
  padding-inline: 8px;
  border-radius: 14px;
  color: #fff;
  background: #385746;
  font-size: 14px;
  font-weight: 700;
  cursor: pointer;
}
.companion button:disabled { opacity: .55; cursor: not-allowed; }
.companion :is(button, a, input, select):focus-visible { outline: 2px solid var(--color-secondary-dark); outline-offset: 2px; }
@media (max-height: 460px) {
  .companion-transcript { min-height: 72px; padding: 9px; }
  .companion-header { min-height: 59px; }
  .companion-open .companion-perch { top: 4px; left: 12px; width: 51px; height: 51px; }
}
</style>
