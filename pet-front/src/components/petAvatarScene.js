import * as THREE from 'three'

const defaults = { cat: '#d9a06d', dog: '#b78055', rabbit: '#b9a58c', default: '#d3a986' }
const colorPattern = /^#[\da-f]{6}$/i

export function templateFor(species) {
  return ({ 猫: 'cat', 狗: 'dog', 兔: 'rabbit' })[species] || 'default'
}

export function buildPet(config) {
  const kind = config.template in defaults ? config.template : 'default'
  const furColor = colorPattern.test(config.fur_color) ? config.fur_color : defaults[kind]
  const main = new THREE.MeshStandardMaterial({ color: furColor, roughness: 0.88 })
  const darker = main.clone()
  const lighter = main.clone()
  const ink = new THREE.MeshStandardMaterial({ color: '#372721', roughness: 0.48 })
  const white = new THREE.MeshBasicMaterial({ color: '#fff9ec' })
  const pink = new THREE.MeshStandardMaterial({ color: '#dc978c', roughness: 0.9 })
  const collarColor = colorPattern.test(config.collar_color) ? config.collar_color : '#428366'
  const collarMaterial = new THREE.MeshStandardMaterial({ color: collarColor, roughness: 0.78 })
  const accent = new THREE.MeshStandardMaterial({ color: '#e9be73', metalness: 0.32, roughness: 0.58 })

  function setFur(color) {
    main.color.set(color)
    darker.color.copy(main.color).lerp(new THREE.Color('#553426'), 0.25)
    lighter.color.copy(main.color).lerp(new THREE.Color('#f9e4cb'), 0.57)
  }
  setFur(furColor)

  const model = new THREE.Group()
  const sphere = new THREE.SphereGeometry(1, 24, 16)
  function ball(group, material, [x, y, z], [rx, ry, rz]) {
    const mesh = new THREE.Mesh(sphere, material)
    mesh.position.set(x, y, z)
    mesh.scale.set(rx, ry, rz)
    group.add(mesh)
    return mesh
  }

  const head = new THREE.Group()
  head.position.set(0, 0.35, 0.16)
  model.add(head)
  const headSize = [0.61, 0.48, 0.46]
  ball(head, main, [0, 0, 0], headSize)
  ball(model, main, [0, -0.51, -0.045], kind === 'dog' ? [0.52, 0.53, 0.46] : [0.47, 0.55, 0.42])
  ball(model, lighter, [0, -0.51, 0.28], [0.32, 0.37, 0.17])

  const face = new THREE.Group()
  head.add(face)
  for (const side of [-1, 1]) {
    ball(model, darker, [0.39 * side, -0.79, -0.01], [0.22, 0.24, 0.26])
    ball(model, main, [0.25 * side, -0.85, 0.34], [0.19, 0.15, 0.25])
    ball(face, lighter, [0.15 * side, -0.16, 0.43], [0.18, 0.13, 0.13])
    ball(face, ink, [0.24 * side, 0.035, 0.42], [0.062, 0.08, 0.04])
    ball(face, white, [0.24 * side - 0.012, 0.059, 0.456], [0.019, 0.019, 0.011])

    if (config.ear_style === 'floppy' || (kind === 'dog' && config.ear_style === 'default')) {
      const ear = ball(head, darker, [0.54 * side, 0.095, -0.035], [0.18, 0.38, 0.18])
      ear.rotation.z = side * 0.26
    } else if (config.ear_style === 'long' || (kind === 'rabbit' && config.ear_style !== 'short')) {
      const ear = ball(head, main, [0.29 * side, 0.58, -0.045], [0.135, 0.42, 0.12])
      const lining = ball(head, pink, [0.291 * side, 0.602, 0.047], [0.08, 0.32, 0.046])
      ear.rotation.z = lining.rotation.z = -side * 0.18
    } else if (kind === 'cat' && config.ear_style !== 'short') {
      const ear = new THREE.Mesh(new THREE.ConeGeometry(0.229, 0.45, 20), main)
      ear.position.set(0.38 * side, 0.43, -0.025)
      ear.scale.z = 0.79
      ear.rotation.z = -side * 0.25
      head.add(ear)
      const lining = ball(head, pink, [0.386 * side, 0.44, 0.115], [0.098, 0.136, 0.065])
      lining.rotation.z = -side * 0.26
    } else {
      ball(head, darker, [0.42 * side, 0.36, -0.08], [0.19, 0.21, 0.16])
      ball(head, pink, [0.42 * side, 0.38, 0.045], [0.11, 0.13, 0.071])
    }
  }
  ball(face, kind === 'dog' ? ink : pink, [0, -0.12, 0.57], [0.077, 0.053, 0.052])

  const collar = new THREE.Mesh(new THREE.TorusGeometry(0.339, 0.043, 9, 32), collarMaterial)
  collar.rotation.x = Math.PI / 2
  collar.position.set(0, -0.115, 0.11)
  model.add(collar)
  ball(model, accent, [0, -0.215, 0.465], [0.084, 0.095, 0.035])

  const tail = new THREE.Group()
  tail.position.set(0.26, -0.67, -0.34)
  model.add(tail)
  if (kind === 'rabbit' || kind === 'default') {
    ball(tail, lighter, [0.19, -0.03, -0.087], [0.18, 0.17, 0.16])
  } else {
    const path = new THREE.CatmullRomCurve3([
      new THREE.Vector3(0, 0, 0),
      new THREE.Vector3(0.33, 0.03, -0.15),
      new THREE.Vector3(0.52, 0.22, -0.12),
      new THREE.Vector3(0.57, kind === 'cat' ? 0.52 : 0.37, 0.01)
    ])
    tail.add(new THREE.Mesh(new THREE.TubeGeometry(path, 16, 0.089, 10, false), darker))
    const end = path.getPoint(1)
    ball(tail, darker, [end.x, end.y, end.z], [0.09, 0.10, 0.09])
  }

  return { model, head, headSize, face, tail, kind, setFur }
}

export function applyPortrait(pet, picture, usePhotoColor) {
  const canvas = document.createElement('canvas')
  const size = 256
  canvas.width = canvas.height = size
  const ctx = canvas.getContext('2d', { willReadFrequently: true })
  const side = Math.min(picture.naturalWidth, picture.naturalHeight)
  if (!ctx || side < 16) return
  ctx.drawImage(picture, (picture.naturalWidth - side) / 2, (picture.naturalHeight - side) / 2, side, side, 0, 0, size, size)

  // Reading guarantees the texture is not tainted by a denied cross-origin image.
  const pixels = ctx.getImageData(98, 112, 60, 46).data
  if (usePhotoColor) {
    const tones = [0, 0, 0]
    for (let i = 0; i < pixels.length; i += 4) {
      for (let channel = 0; channel < 3; channel += 1) tones[channel] += pixels[i + channel] * 4 / pixels.length / 255
    }
    const color = new THREE.Color().setRGB(...tones)
    color.convertSRGBToLinear()
    const hsl = color.getHSL({})
    color.setHSL(hsl.h, Math.min(hsl.s * 0.70, 0.38), THREE.MathUtils.clamp(hsl.l, 0.13, 0.8))
    pet.setFur(color)
  }

  const alpha = ctx.createRadialGradient(size / 2, size / 2, size * 0.36, size / 2, size / 2, size * 0.49)
  alpha.addColorStop(0, '#fff')
  alpha.addColorStop(1, 'transparent')
  ctx.globalCompositeOperation = 'destination-in'
  ctx.fillStyle = alpha
  ctx.fillRect(0, 0, size, size)

  // Project onto the rounded front of the 3D head. Unlike a flat badge, it turns away from the camera.
  const surface = new THREE.PlaneGeometry(2, 2, 22, 22)
  const positions = surface.getAttribute('position')
  const [rx, ry, rz] = pet.headSize
  for (let i = 0; i < positions.count; i += 1) {
    const x = positions.getX(i) * 0.93
    const y = positions.getY(i) * 0.94
    const z = Math.sqrt(Math.max(0, 1 - x * x - y * y))
    positions.setXYZ(i, x * rx, y * ry, z * rz + 0.021)
  }
  surface.computeVertexNormals()
  const texture = new THREE.CanvasTexture(canvas)
  texture.encoding = THREE.sRGBEncoding
  const material = new THREE.MeshBasicMaterial({ map: texture, transparent: true, depthWrite: false, alphaTest: 0.025 })
  const portrait = new THREE.Mesh(surface, material)
  portrait.renderOrder = 1
  pet.face.visible = false
  pet.head.add(portrait)
}

export function disposePet(model) {
  const geometry = new Set()
  const materials = new Set()
  model.traverse(mesh => {
    if (!mesh.isMesh) return
    geometry.add(mesh.geometry)
    materials.add(mesh.material)
  })
  geometry.forEach(item => item.dispose())
  materials.forEach(item => {
    item.map?.dispose()
    item.dispose()
  })
}
