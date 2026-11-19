<template>
  <div class="pet-3d-avatar-container" ref="containerRef">
    <!-- 3D Canvas -->
    <div class="canvas-wrapper" v-if="webglSupported">
      <canvas ref="canvasRef"></canvas>
      <!-- 交互提示 -->
      <div class="interact-hint">拖拽旋转 | 滚轮缩放</div>
    </div>

    <!-- WebGL 不支持降级 -->
    <div class="fallback-avatar" v-else>
      <div class="photo-fallback" v-if="config?.photo_path">
        <img :src="config.photo_path" :alt="petName" />
      </div>
      <div class="text-fallback" v-else>
        <i :class="petSpecies === '猫' ? 'fas fa-cat' : 'fas fa-dog'"></i>
        <p>{{ petName }}</p>
      </div>
    </div>

    <!-- 配置面板 -->
    <div class="config-panel" v-if="editable">
      <el-card>
        <template #header>
          <div class="card-header">
            <span>头像配置</span>
            <el-button type="primary" size="small" @click="saveConfig">保存</el-button>
          </div>
        </template>

        <!-- 模板选择 -->
        <el-form-item label="模板">
          <el-radio-group v-model="formData.template">
            <el-radio label="cat">猫</el-radio>
            <el-radio label="dog">狗</el-radio>
            <el-radio label="default">通用</el-radio>
          </el-radio-group>
        </el-form-item>

        <!-- 毛色选择 -->
        <el-form-item label="毛色">
          <el-color-picker v-model="formData.fur_color" show-alpha />
        </el-form-item>

        <!-- 耳朵样式 -->
        <el-form-item label="耳朵">
          <el-select v-model="formData.ear_style">
            <el-option label="默认" value="default" />
            <el-option label="长耳" value="long" />
            <el-option label="短耳" value="short" />
            <el-option label="垂耳" value="floppy" />
          </el-select>
        </el-form-item>

        <!-- 项圈颜色 -->
        <el-form-item label="项圈">
          <el-color-picker v-model="formData.collar_color" />
        </el-form-item>

        <!-- 照片上传 -->
        <el-form-item label="照片">
          <el-upload
            action="/api/upload/photo"
            :on-success="onPhotoUpload"
            :show-file-list="false"
          >
            <el-button type="primary" size="small">选择照片</el-button>
          </el-upload>
          <div class="photo-preview" v-if="formData.photo_path">
            <img :src="formData.photo_path" />
          </div>
        </el-form-item>
      </el-card>
    </div>

    <!-- 动画控制 -->
    <div class="animation-controls" v-if="webglSupported && !editable">
      <el-button-group>
        <el-button @click="playAnimation('greet')">打招呼</el-button>
        <el-button @click="playAnimation('tilt')">歪头</el-button>
        <el-button @click="playAnimation('alert')">提醒</el-button>
      </el-button-group>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import * as THREE from 'three'

interface AvatarConfig {
  template: string
  photo_path?: string
  fur_color: string
  ear_style: string
  collar_color: string
}

interface Props {
  petId: number
  petName: string
  petSpecies: string
  editable?: boolean
  autoPlay?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  editable: false,
  autoPlay: true,
})

const emit = defineEmits(['configSaved']())

// 状态
const config = ref<AvatarConfig | null>(null)
const formData = ref<AvatarConfig>({
  template: 'cat',
  fur_color: '#FF9800',
  ear_style: 'default',
  collar_color: '#FF69B4',
})

const containerRef = ref<HTMLElement>()
const canvasRef = ref<HTMLCanvasElement>()
const webglSupported = ref(true)

// Three.js 对象
let scene: THREE.Scene
let camera: THREE.PerspectiveCamera
let renderer: THREE.WebGLRenderer
let petMesh: THREE.Group
let animationId: number

// 初始化 Three.js
const initThreeJS = () => {
  if (!canvasRef.value || !containerRef.value) return

  // 检查 WebGL 支持
  const canvas = canvasRef.value
  const gl = canvas.getContext('webgl') || canvas.getContext('webgl2')
  if (!gl) {
    webglSupported.value = false
    return
  }

  // 场景设置
  scene = new THREE.Scene()
  scene.background = new THREE.Color(0xf5f5f5)

  // 相机
  const width = containerRef.value.clientWidth
  const height = containerRef.value.clientHeight
  camera = new THREE.PerspectiveCamera(75, width / height, 0.1, 1000)
  camera.position.z = 5

  // 渲染器
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true })
  renderer.setSize(width, height)
  renderer.setPixelRatio(window.devicePixelRatio)

  // 灯光
  const light1 = new THREE.DirectionalLight(0xffffff, 0.8)
  light1.position.set(5, 5, 5)
  scene.add(light1)

  const light2 = new THREE.AmbientLight(0xffffff, 0.4)
  scene.add(light2)

  // 创建宠物模型
  createPetMesh()

  // 鼠标交互
  setupMouseControls()

  // 动画循环
  animate()
}

// 创建宠物 3D 模型
const createPetMesh = () => {
  petMesh = new THREE.Group()

  const template = formData.value.template
  const furColor = new THREE.Color(formData.value.fur_color)

  if (template === 'cat') {
    createCat(furColor)
  } else if (template === 'dog') {
    createDog(furColor)
  } else {
    createDefault(furColor)
  }

  scene.add(petMesh)
}

// 猫模型
const createCat = (color: THREE.Color) => {
  // 身体
  const bodyGeometry = new THREE.SphereGeometry(1, 32, 32)
  const bodyMaterial = new THREE.MeshPhongMaterial({ color })
  const body = new THREE.Mesh(bodyGeometry, bodyMaterial)
  body.scale.set(1, 1.3, 0.8)
  petMesh.add(body)

  // 头部
  const headGeometry = new THREE.SphereGeometry(0.6, 32, 32)
  const head = new THREE.Mesh(headGeometry, bodyMaterial)
  head.position.y = 1.5
  petMesh.add(head)

  // 耳朵
  const earGeometry = new THREE.ConeGeometry(0.25, 0.8, 8)
  const leftEar = new THREE.Mesh(earGeometry, bodyMaterial)
  leftEar.position.set(-0.3, 2.2, 0)
  leftEar.rotation.z = 0.3

  const rightEar = new THREE.Mesh(earGeometry, bodyMaterial)
  rightEar.position.set(0.3, 2.2, 0)
  rightEar.rotation.z = -0.3

  petMesh.add(leftEar, rightEar)

  // 项圈
  const collarColor = new THREE.Color(formData.value.collar_color)
  const collarGeometry = new THREE.TorusGeometry(0.65, 0.1, 8, 32)
  const collarMaterial = new THREE.MeshPhongMaterial({ color: collarColor })
  const collar = new THREE.Mesh(collarGeometry, collarMaterial)
  collar.position.y = 1.1
  collar.rotation.x = Math.PI / 2.5
  petMesh.add(collar)

  // 照片贴图（胸前徽章）
  if (formData.value.photo_path) {
    addPhotoBadge(head, formData.value.photo_path)
  }
}

// 狗模型
const createDog = (color: THREE.Color) => {
  // 身体（长条形）
  const bodyGeometry = new THREE.CylinderGeometry(0.6, 0.5, 2, 8)
  const bodyMaterial = new THREE.MeshPhongMaterial({ color })
  const body = new THREE.Mesh(bodyGeometry, bodyMaterial)
  body.rotation.z = Math.PI / 6
  petMesh.add(body)

  // 头部
  const headGeometry = new THREE.SphereGeometry(0.5, 32, 32)
  const head = new THREE.Mesh(headGeometry, bodyMaterial)
  head.position.set(0.8, 0.5, 0)
  petMesh.add(head)

  // 耳朵（垂耳）
  const earGeometry = new THREE.SphereGeometry(0.2, 16, 16)
  const leftEar = new THREE.Mesh(earGeometry, bodyMaterial)
  leftEar.position.set(0.2, 0.8, 0.5)
  leftEar.scale.set(1, 1.5, 0.5)

  const rightEar = new THREE.Mesh(earGeometry, bodyMaterial)
  rightEar.position.set(0.2, 0.8, -0.5)
  rightEar.scale.set(1, 1.5, 0.5)

  petMesh.add(leftEar, rightEar)

  // 项圈
  const collarColor = new THREE.Color(formData.value.collar_color)
  const collarGeometry = new THREE.TorusGeometry(0.55, 0.08, 8, 24)
  const collarMaterial = new THREE.MeshPhongMaterial({ color: collarColor })
  const collar = new THREE.Mesh(collarGeometry, collarMaterial)
  collar.position.set(0.7, 0.5, 0)
  collar.rotation.z = Math.PI / 4
  petMesh.add(collar)

  // 尾巴
  const tailGeometry = new THREE.ConeGeometry(0.2, 1.5, 8)
  const tail = new THREE.Mesh(tailGeometry, bodyMaterial)
  tail.position.set(-1.2, 0, 0)
  tail.rotation.z = Math.PI / 3
  petMesh.add(tail)

  if (formData.value.photo_path) {
    addPhotoBadge(head, formData.value.photo_path)
  }
}

// 通用模型
const createDefault = (color: THREE.Color) => {
  const geometry = new THREE.IcosahedronGeometry(1, 4)
  const material = new THREE.MeshPhongMaterial({ color })
  const mesh = new THREE.Mesh(geometry, material)
  petMesh.add(mesh)
}

// 添加照片徽章
const addPhotoBadge = (parent: THREE.Mesh, photoPath: string) => {
  const canvas = document.createElement('canvas')
  const ctx = canvas.getContext('2d')!
  canvas.width = 256
  canvas.height = 256

  // 圆形裁剪
  ctx.beginPath()
  ctx.arc(128, 128, 128, 0, Math.PI * 2)
  ctx.clip()

  // 加载图片
  const img = new Image()
  img.onload = () => {
    ctx.drawImage(img, 0, 0, 256, 256)
    const texture = new THREE.CanvasTexture(canvas)
    const badgeGeometry = new THREE.PlaneGeometry(0.5, 0.5)
    const badgeMaterial = new THREE.MeshBasicMaterial({ map: texture })
    const badge = new THREE.Mesh(badgeGeometry, badgeMaterial)
    badge.position.z = 0.5
    parent.add(badge)
  }
  img.src = photoPath
}

// 鼠标控制
const setupMouseControls = () => {
  let isDragging = false
  let previousMousePosition = { x: 0, y: 0 }

  canvasRef.value?.addEventListener('mousedown', (e) => {
    isDragging = true
    previousMousePosition = { x: e.clientX, y: e.clientY }
  })

  document.addEventListener('mousemove', (e) => {
    if (!isDragging) return
    const deltaX = e.clientX - previousMousePosition.x
    const deltaY = e.clientY - previousMousePosition.y
    petMesh.rotation.y += deltaX * 0.005
    petMesh.rotation.x += deltaY * 0.005
  })

  document.addEventListener('mouseup', () => {
    isDragging = false
  })

  canvasRef.value?.addEventListener('wheel', (e) => {
    e.preventDefault()
    camera.position.z += e.deltaY * 0.01
    camera.position.z = Math.max(2, Math.min(10, camera.position.z))
  })
}

// 动画播放
const playAnimation = (type: string) => {
  const duration = 0.5
  const startTime = Date.now()

  const animateFrame = () => {
    const elapsed = (Date.now() - startTime) / 1000
    const progress = Math.min(elapsed / duration, 1)

    if (type === 'greet') {
      petMesh.rotation.y = Math.sin(progress * Math.PI) * 0.3
    } else if (type === 'tilt') {
      petMesh.rotation.z = Math.sin(progress * Math.PI) * 0.2
    } else if (type === 'alert') {
      petMesh.position.y = Math.sin(progress * Math.PI * 2) * 0.1
    }

    if (progress < 1) {
      requestAnimationFrame(animateFrame)
    }
  }
  animateFrame()
}

// 主动画循环
const animate = () => {
  animationId = requestAnimationFrame(animate)
  renderer.render(scene, camera)
}

// 加载配置
const loadConfig = async () => {
  try {
    const res = await fetch(`/api/consultation/avatar/${props.petId}`)
    const data = await res.json()
    config.value = data
    formData.value = { ...data }
  } catch (e) {
    console.error('加载配置失败', e)
  }
}

// 保存配置
const saveConfig = async () => {
  try {
    const res = await fetch(`/api/consultation/avatar/${props.petId}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(formData.value),
    })
    if (res.ok) {
      config.value = formData.value
      // 重新渲染模型
      scene.remove(petMesh)
      createPetMesh()
      emit('configSaved')
    }
  } catch (e) {
    console.error('保存配置失败', e)
  }
}

const onPhotoUpload = (response: any) => {
  if (response.path) {
    formData.value.photo_path = response.path
  }
}

onMounted(() => {
  loadConfig()
  setTimeout(initThreeJS, 100)
})
</script>

<style scoped lang="css">
.pet-3d-avatar-container {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  width: 100%;
  max-width: 600px;
}

.canvas-wrapper {
  position: relative;
  width: 100%;
  aspect-ratio: 1;
  background: #f5f5f5;
  border-radius: 8px;
  overflow: hidden;
}

canvas {
  width: 100%;
  height: 100%;
  display: block;
}

.interact-hint {
  position: absolute;
  bottom: 10px;
  right: 10px;
  font-size: 12px;
  color: #999;
  background: rgba(255, 255, 255, 0.8);
  padding: 4px 8px;
  border-radius: 4px;
}

.fallback-avatar {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  aspect-ratio: 1;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 8px;
  color: white;
  font-size: 48px;
}

.photo-fallback img,
.text-fallback {
  max-width: 100%;
  max-height: 100%;
}

.photo-preview {
  margin-top: 8px;
  width: 100px;
  height: 100px;
  overflow: hidden;
  border-radius: 4px;
}

.photo-preview img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.config-panel {
  width: 100%;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.animation-controls {
  display: flex;
  justify-content: center;
  gap: 8px;
}

@media (max-width: 768px) {
  .pet-3d-avatar-container {
    max-width: 100%;
  }
}
</style>
