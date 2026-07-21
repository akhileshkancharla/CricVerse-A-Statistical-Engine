<template>
  <span class="identity"><img v-if="imageUrl" :src="imageUrl" :alt="''" class="portrait" @error="imageFailed = true"><span v-else class="portrait fallback" aria-hidden="true">{{ initials }}</span><span class="copy"><b>{{ player.name }}</b><small>{{ descriptor }}</small></span></span>
</template>
<script setup lang="ts">
import { computed, ref } from 'vue'
const props = defineProps<{ player: { name: string; canonical_name?: string; metadata?: Record<string, string | boolean | null> } }>()
const imageFailed = ref(false)
const imageUrl = computed(() => imageFailed.value ? null : props.player.metadata?.image_url as string | null)
const initials = computed(() => props.player.name.split(/\s+/).slice(0, 2).map(word => word[0]).join('').toUpperCase())
const descriptor = computed(() => {
  const metadata = props.player.metadata ?? {}; const traits = [metadata.role, metadata.batting_style, metadata.bowling_style].filter(Boolean)
  return traits.length ? traits.join(' · ') : 'Canonical player · metadata pending review'
})
</script>
<style scoped>.identity{min-width:0;display:flex;align-items:center;gap:.65rem}.portrait{width:2.55rem;height:2.55rem;flex:0 0 auto;border-radius:50%;object-fit:cover;border:1px solid #fff4}.fallback{display:grid;place-items:center;background:#a8bed0;color:#101010;font-size:.73rem;font-weight:900}.copy{min-width:0;display:grid;gap:.15rem}.copy b{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.copy small{overflow:hidden;color:#bac7d0;font-size:.72rem;line-height:1.2;text-overflow:ellipsis;white-space:nowrap}</style>
