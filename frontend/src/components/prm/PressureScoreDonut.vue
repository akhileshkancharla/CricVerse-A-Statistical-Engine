<template><section class="donut" :aria-label="`${label}: ${display}`"><div class="ring" :style="{ background: `conic-gradient(${color} ${percentage}%, rgba(255,255,255,.14) 0)` }"><div class="score"><strong>{{ display }}</strong><span>/ 100</span></div></div><p>{{ label }}</p></section></template>
<script setup lang="ts">
import { computed } from 'vue'
const props = withDefaults(defineProps<{ label: string; value: number | null | undefined; color?: string }>(), { color: '#64e89a' })
const numeric = computed(() => Number.isFinite(props.value) ? Number(props.value) : null)
const percentage = computed(() => Math.max(0, Math.min(100, numeric.value ?? 0)))
const display = computed(() => numeric.value === null ? '—' : numeric.value.toFixed(1))
</script>
<style scoped>.donut{display:grid;justify-items:center;gap:.75rem;margin:0}.ring{align-items:center;border-radius:50%;display:grid;height:150px;justify-items:center;position:relative;width:150px}.ring::before{background:rgba(8,8,8,.72);border-radius:50%;content:"";inset:18px;position:absolute}.score{display:grid;justify-items:center;line-height:1;position:relative}.score strong{font-size:1.7rem;letter-spacing:-.07em}.score span,.donut p{color:#c4ccd2;font-size:.72rem;margin:.3rem 0 0}.donut p{font-size:.88rem;font-weight:700}</style>
