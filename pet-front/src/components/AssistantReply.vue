<template>
  <div class="assistant-reply">
    <component
      :is="block.tag"
      v-for="(block, index) in blocks"
      :key="index"
      :start="block.start"
    >
      <template v-if="block.tag === 'ul' || block.tag === 'ol'">
        <li v-for="(item, itemIndex) in block.items" :key="itemIndex">
          <component v-for="(part, partIndex) in item" :key="partIndex" :is="part.tag">{{ part.text }}</component>
        </li>
      </template>
      <template v-else>
        <component v-for="(part, partIndex) in block.items[0]" :key="partIndex" :is="part.tag">{{ part.text }}</component>
      </template>
    </component>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({ text: { type: String, required: true } })

function inline(text) {
  return text.split(/\*\*([^*\n]+)\*\*/).map((part, index) => ({
    tag: index % 2 ? 'strong' : 'span',
    text: part,
  }))
}

const blocks = computed(() => {
  const result = []
  let list = null
  for (const rawLine of props.text.split('\n')) {
    const line = rawLine.trim()
    const bullet = line.match(/^(?:[-*+]\s+|(\d+)[.)]\s+)(.+)$/)
    if (bullet) {
      const tag = bullet[1] ? 'ol' : 'ul'
      if (list?.tag !== tag) {
        list = { tag, start: bullet[1], items: [] }
        result.push(list)
      }
      list.items.push(inline(bullet[2]))
      continue
    }

    list = null
    if (!line) continue
    const heading = line.match(/^#{1,6}\s+(.+)$/)
    const quote = line.match(/^>\s*(.+)$/)
    result.push({
      tag: heading ? 'h4' : quote ? 'blockquote' : 'p',
      items: [inline(heading?.[1] ?? quote?.[1] ?? line)],
    })
  }
  return result
})
</script>

<style scoped>
.assistant-reply {
  overflow-wrap: anywhere;
  white-space: normal;
}
.assistant-reply > * + * { margin-top: 0.45em; }
.assistant-reply h4 { font-weight: 650; }
.assistant-reply ul,
.assistant-reply ol { padding-inline-start: 1.4em; }
.assistant-reply ul { list-style: disc; }
.assistant-reply ol { list-style: decimal; }
.assistant-reply li + li { margin-top: 0.2em; }
.assistant-reply blockquote {
  border-inline-start: 2px solid currentColor;
  padding-inline-start: 0.7em;
}
</style>
