<template>
  <component :is="compact ? 'span' : 'div'" class="pet-avatar" :class="{ compact }">
    <span ref="stage" class="pet-stage">
      <canvas
        v-show="state === 'ready'"
        ref="canvas"
        :aria-hidden="compact ? 'true' : undefined"
        :aria-label="compact ? undefined : `${petName}的 3D 形象，可拖动旋转`"
        :tabindex="compact ? -1 : 0"
        @pointerdown="startDrag"
        @pointermove="moveDrag"
        @pointerup="endDrag"
        @pointercancel="endDrag"
        @lostpointercapture="endDrag"
        @keydown="rotateWithKeyboard"
        @wheel="zoom"
        @webglcontextlost="loseContext"
        @webglcontextrestored="restoreContext"
      />
      <span v-if="state !== 'ready'" class="stage-fallback" :aria-hidden="compact ? 'true' : undefined">
        <img v-if="portraitUrl && brokenPortrait !== portraitUrl" :src="portraitUrl" :alt="compact ? '' : petName" @error="brokenPortrait = portraitUrl" />
        <span v-else aria-hidden="true">{{ emoji }}</span>
      </span>
      <span v-if="!compact && state === 'ready'" class="stage-help">拖动看看它</span>
    </span>

    <p v-if="!compact && state === 'fallback'" class="avatar-note">当前设备无法显示 3D，已切换为照片或物种头像。</p>
    <div v-if="!compact && !editable && state === 'ready'" class="pose-actions">
      <el-button round size="small" @click="playAnimation('greet')">打招呼</el-button>
      <el-button round size="small" @click="playAnimation('tilt')">歪个头</el-button>
    </div>

    <div v-if="editable && petId" class="avatar-settings">
      <p class="avatar-note">照片会自动裁剪贴到 3D 模板的脸部。正脸、居中的照片效果更自然。</p>
      <el-form label-position="top" :disabled="configLoading || saving" @submit.prevent="saveConfig">
        <div class="avatar-fields">
          <el-form-item label="形象">
            <el-select v-model="form.template" :teleported="false">
              <el-option label="猫" value="cat" />
              <el-option label="狗" value="dog" />
              <el-option label="兔" value="rabbit" />
              <el-option label="通用" value="default" />
            </el-select>
          </el-form-item>
          <el-form-item label="耳朵">
            <el-select v-model="form.ear_style" :teleported="false">
              <el-option label="随模板" value="default" />
              <el-option label="长耳" value="long" />
              <el-option label="短耳" value="short" />
              <el-option label="垂耳" value="floppy" />
            </el-select>
          </el-form-item>
          <el-form-item label="毛色（留空随照片）"><el-color-picker v-model="furChoice" /></el-form-item>
          <el-form-item label="项圈颜色"><el-color-picker v-model="collarChoice" /></el-form-item>
        </div>
        <el-button type="primary" round native-type="submit" :loading="saving" :disabled="configLoading">保存桌宠形象</el-button>
      </el-form>
    </div>
  </component>
</template>

<script setup>
import { computed, onMounted, onBeforeUnmount, reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import * as THREE from 'three'
import request, { API_BASE } from '../api/request'
import { applyPortrait, buildPet, disposePet, templateFor } from './petAvatarScene'

const props = defineProps({
  petId: { type: Number, default: null },
  petName: { type: String, default: '小伙伴' },
  petSpecies: { type: String, default: '' },
  petPhoto: { type: String, default: null },
  compact: Boolean,
  editable: Boolean,
  autoPlay: { type: Boolean, default: true }
})
const emit = defineEmits(['configSaved'])
const stage = ref(null)
const canvas = ref(null)
const state = ref('loading')
const configLoading = ref(false)
const saving = ref(false)
const brokenPortrait = ref('')
const remotePhoto = ref(null)
const changedPhoto = ref(null)
const form = reactive(defaults())
const emoji = computed(() => ({ 猫: '🐱', 狗: '🐶', 兔: '🐰', 鸟: '🐦', 仓鼠: '🐹', 龟: '🐢' })[props.petSpecies] || '🐾')
const colorPattern = /^#[0-9a-f]{6}$/i
const portraitUrl = computed(() => {
  const path = changedPhoto.value || props.petPhoto || remotePhoto.value
  return typeof path === 'string' && /^\/static\/photos\/[\w.-]+$/i.test(path) ? API_BASE + path : ''
})
const furChoice = computed({
  get: () => form.fur_color === 'default' ? null : form.fur_color,
  set: color => { form.fur_color = color || 'default' }
})
const collarChoice = computed({
  get: () => form.collar_color === 'default' ? null : form.collar_color,
  set: color => { form.collar_color = color || 'default' }
})

const avatarEvent = 'pet-avatar-changed'
let mounted = false
let settingsRequest = 0
let scene, camera, renderer, pet, resizeObserver, intersectionObserver, reducedMotionQuery
let animationFrame = 0
let lastRender = 0
let visible = true
let yaw = -0.14
let pitch = 0
let cameraZoom = 1
let drag = null
let gesture = null
let portraitLoading = null

function defaults() {
  return { template: templateFor(props.petSpecies), fur_color: 'default', ear_style: 'default', collar_color: 'default' }
}

function updateForm(response) {
  const fallback = defaults()
  Object.assign(form, {
    template: response.id && ['cat', 'dog', 'rabbit', 'default'].includes(response.template) ? response.template : fallback.template,
    fur_color: colorPattern.test(response.fur_color) ? response.fur_color : fallback.fur_color,
    ear_style: ['default', 'long', 'short', 'floppy'].includes(response.ear_style) ? response.ear_style : fallback.ear_style,
    collar_color: colorPattern.test(response.collar_color) ? response.collar_color : fallback.collar_color
  })
  remotePhoto.value = response.photo_path || null
}

async function loadConfig() {
  const version = ++settingsRequest
  if (!props.petId) {
    configLoading.value = false
    return
  }
  configLoading.value = true
  try {
    const response = await request.get(`/api/consultation/avatar/${props.petId}`, { timeout: 6000, silentError: true })
    if (version === settingsRequest) updateForm(response)
  } catch {
    // The locally available photo and species template remain usable.
  } finally {
    if (version === settingsRequest) configLoading.value = false
  }
}

async function saveConfig() {
  if (saving.value || !props.petId) return
  const petId = props.petId
  saving.value = true
  try {
    const result = await request.post(`/api/consultation/avatar/${petId}`, { ...form })
    if (petId === props.petId) updateForm(result)
    emit('configSaved', result)
    window.dispatchEvent(new CustomEvent(avatarEvent, { detail: { petId, config: result } }))
    ElMessage.success('桌宠形象已保存')
  } catch {
    // The request interceptor displays failures and the form stays editable.
  } finally {
    saving.value = false
  }
}

function syncAvatar(event) {
  const { detail } = event
  if (detail?.petId !== props.petId) return
  if (detail.config) {
    settingsRequest += 1
    configLoading.value = false
    updateForm(detail.config)
  } else if (detail.photo) {
    changedPhoto.value = detail.photo
  } else {
    loadConfig()
  }
}

function createScene() {
  if (!stage.value || !canvas.value) return
  try {
    renderer = new THREE.WebGLRenderer({ canvas: canvas.value, antialias: true, alpha: true, powerPreference: 'low-power' })
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, props.compact ? 1.5 : 2))
    renderer.outputEncoding = THREE.sRGBEncoding
    camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 50)
    camera.position.set(0, 0.4, 6)
    camera.lookAt(0, 0.12, 0)
    scene = new THREE.Scene()
    scene.add(new THREE.HemisphereLight('#fff7e7', '#aa8e78', 1.72))
    const key = new THREE.DirectionalLight('#fff2e7', 1.5)
    key.position.set(-3, 5, 6)
    scene.add(key)
    const fill = new THREE.DirectionalLight('#e9f8ff', 0.65)
    fill.position.set(4, 1, -3)
    scene.add(fill)
    state.value = 'ready'
    replacePet()
  } catch {
    state.value = 'fallback'
    clearScene()
  }
}

function replacePet() {
  if (!scene || state.value !== 'ready') return
  if (portraitLoading) {
    portraitLoading.onload = null
    portraitLoading.onerror = null
    portraitLoading = null
  }
  if (pet) {
    scene.remove(pet.model)
    disposePet(pet.model)
  }
  const selected = buildPet(form)
  pet = selected
  scene.add(pet.model)
  resize()
  if (!portraitUrl.value) return

  const picture = new Image()
  if (new URL(portraitUrl.value, window.location.href).origin !== window.location.origin) picture.crossOrigin = 'anonymous'
  picture.onload = () => {
    portraitLoading = null
    if (!mounted || pet !== selected || state.value !== 'ready') return
    try {
      applyPortrait(selected, picture, form.fur_color === 'default')
      requestFrame()
    } catch {
      // A blocked/unsupported photo still leaves an interactive 3D template.
    }
  }
  picture.onerror = () => { portraitLoading = null }
  portraitLoading = picture
  picture.src = portraitUrl.value
}

function resize() {
  if (!renderer || !camera || !stage.value || !pet) return
  const { clientWidth, clientHeight } = stage.value
  if (!clientWidth || !clientHeight) return
  renderer.setSize(clientWidth, clientHeight, false)
  const halfHeight = form.ear_style === 'long' || pet.kind === 'rabbit' ? 1.33 : 1.18
  const halfWidth = halfHeight * clientWidth / clientHeight
  camera.left = -halfWidth
  camera.right = halfWidth
  camera.top = halfHeight
  camera.bottom = -halfHeight
  camera.zoom = cameraZoom
  camera.updateProjectionMatrix()
  requestFrame()
}

function requestFrame() {
  if (mounted && renderer && visible && !document.hidden && !animationFrame && state.value === 'ready') {
    animationFrame = requestAnimationFrame(paint)
  }
}

function paint(now) {
  animationFrame = 0
  if (!pet || !renderer || !visible || document.hidden || state.value !== 'ready') return
  const idle = props.autoPlay && !reducedMotionQuery?.matches && !drag
  if (!idle || now - lastRender >= (props.compact ? 32 : 16) || gesture) {
    const t = now / 1000
    let bounce = 0
    let nod = 0
    let tilt = 0
    if (gesture) {
      const progress = (now - gesture.started) / 680
      const arc = Math.sin(Math.PI * THREE.MathUtils.clamp(progress, 0, 1))
      if (gesture.name === 'tilt') tilt = arc * 0.24
      else if (gesture.name === 'alert') bounce = arc * 0.21
      else nod = arc * 0.20
      if (progress >= 1) gesture = null
    }
    pet.model.position.y = (idle ? Math.sin(t * 2.5) * 0.045 : 0) + bounce
    pet.model.rotation.y = yaw + (idle ? Math.sin(t * 1.2) * 0.1 : 0)
    pet.model.rotation.x = pitch + nod
    pet.model.rotation.z = tilt
    pet.tail.rotation.y = idle ? Math.sin(t * 5) * 0.16 : 0
    renderer.render(scene, camera)
    lastRender = now
  }
  if (idle || gesture) requestFrame()
}

function playAnimation(name = 'greet') {
  if (!pet || reducedMotionQuery?.matches) return
  gesture = { name, started: performance.now() }
  requestFrame()
}
defineExpose({ playAnimation })

function startDrag(event) {
  if (props.compact || event.button !== 0 || drag) return
  drag = { pointerId: event.pointerId, x: event.clientX, y: event.clientY, moved: false }
  canvas.value?.setPointerCapture(event.pointerId)
}

function moveDrag(event) {
  if (drag?.pointerId !== event.pointerId) return
  const dx = event.clientX - drag.x
  const dy = event.clientY - drag.y
  yaw += dx * 0.012
  pitch = THREE.MathUtils.clamp(pitch + dy * 0.008, -0.42, 0.42)
  drag.moved ||= dx !== 0 || dy !== 0
  drag.x = event.clientX
  drag.y = event.clientY
  requestFrame()
}

function endDrag(event) {
  if (drag?.pointerId !== event.pointerId) return
  if (!drag.moved && event.type === 'pointerup') playAnimation()
  drag = null
  requestFrame()
}

function rotateWithKeyboard(event) {
  if (props.compact || !['ArrowLeft', 'ArrowRight', 'Enter', ' '].includes(event.key)) return
  event.preventDefault()
  if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') yaw += event.key === 'ArrowLeft' ? -0.20 : 0.20
  else playAnimation()
  requestFrame()
}

function zoom(event) {
  if (props.compact || !event.ctrlKey) return
  event.preventDefault()
  cameraZoom = THREE.MathUtils.clamp(cameraZoom - event.deltaY * 0.002, 0.8, 1.7)
  resize()
}

function loseContext(event) {
  event.preventDefault()
  state.value = 'fallback'
  if (animationFrame) cancelAnimationFrame(animationFrame)
  animationFrame = 0
}

function restoreContext() {
  clearScene()
  createScene()
}

function clearScene() {
  if (portraitLoading) {
    portraitLoading.onload = null
    portraitLoading.onerror = null
    portraitLoading = null
  }
  if (animationFrame) cancelAnimationFrame(animationFrame)
  animationFrame = 0
  if (pet) disposePet(pet.model)
  renderer?.dispose()
  renderer = scene = camera = pet = null
}

watch(() => [props.petId, props.petSpecies], () => {
  changedPhoto.value = null
  remotePhoto.value = null
  brokenPortrait.value = ''
  yaw = -0.14
  pitch = 0
  cameraZoom = 1
  gesture = null
  drag = null
  Object.assign(form, defaults())
  if (mounted) loadConfig()
})
watch(() => props.petPhoto, value => {
  if (value) changedPhoto.value = null
})
watch([() => form.template, () => form.fur_color, () => form.ear_style, () => form.collar_color, portraitUrl], replacePet)
watch(() => props.autoPlay, requestFrame)

onMounted(() => {
  mounted = true
  reducedMotionQuery = window.matchMedia('(prefers-reduced-motion: reduce)')
  reducedMotionQuery.addEventListener('change', requestFrame)
  document.addEventListener('visibilitychange', requestFrame)
  window.addEventListener(avatarEvent, syncAvatar)
  if (!props.compact) {
    if (typeof ResizeObserver !== 'undefined') {
      resizeObserver = new ResizeObserver(resize)
      resizeObserver.observe(stage.value)
    } else {
      window.addEventListener('resize', resize)
    }
    if (typeof IntersectionObserver !== 'undefined') {
      intersectionObserver = new IntersectionObserver(([entry]) => {
        visible = entry.isIntersecting
        if (visible) requestFrame()
      })
      intersectionObserver.observe(stage.value)
    }
  }
  createScene()
  loadConfig()
})

onBeforeUnmount(() => {
  mounted = false
  settingsRequest += 1
  resizeObserver?.disconnect()
  intersectionObserver?.disconnect()
  reducedMotionQuery?.removeEventListener('change', requestFrame)
  document.removeEventListener('visibilitychange', requestFrame)
  window.removeEventListener('resize', resize)
  window.removeEventListener(avatarEvent, syncAvatar)
  clearScene()
})
</script>

<style scoped>
.pet-avatar { display: grid; gap: 12px; width: 100%; min-width: 0; }
.pet-stage {
  position: relative;
  display: grid;
  width: 100%;
  aspect-ratio: 1;
  max-height: 292px;
  overflow: hidden;
  place-items: center;
  border-radius: 22px;
  background: radial-gradient(ellipse at 55% 64%, color-mix(in srgb, var(--color-secondary-light) 60%, var(--color-bg-card)), var(--color-bg));
}
canvas { display: block; width: 100%; height: 100%; touch-action: pan-y; cursor: grab; }
canvas:active { cursor: grabbing; }
canvas:focus-visible { outline: 2px solid var(--color-primary-dark); outline-offset: -3px; }
.stage-fallback { display: grid; place-items: center; width: min(68%, 172px); aspect-ratio: 1; align-items: center; font-size: 3.5rem; }
.stage-fallback img { width: 100%; height: 100%; object-fit: cover; border-radius: 32%; }
.stage-help { position: absolute; right: 10px; bottom: 9px; color: var(--color-text-secondary); font-size: 12px; pointer-events: none; }
.pose-actions { display: flex; justify-content: center; gap: 5px; }
.avatar-note { margin: 0 0 10px; color: var(--color-text-secondary); font-size: 13px; line-height: 1.6; }
.avatar-fields { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); column-gap: 12px; }
.avatar-fields :deep(.el-select) { width: 100%; }
.compact, .compact .pet-stage { display: block; width: 100%; height: 100%; aspect-ratio: 1; }
.compact .pet-stage { background: none; border-radius: 0; }
.compact .stage-fallback { width: 100%; height: 100%; font-size: 2.15rem; }
.compact .stage-fallback img { width: 78%; height: 78%; border-radius: 50%; }
.compact canvas { cursor: inherit; }
</style>
