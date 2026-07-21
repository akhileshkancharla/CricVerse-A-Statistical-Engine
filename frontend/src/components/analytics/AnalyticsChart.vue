<template><section class="chart-card"><div class="chart-heading"><div><p class="eyebrow">{{ eyebrow }}</p><h3>{{ title }}</h3></div><slot name="action"/></div><div class="canvas-wrap"><canvas ref="canvas" :aria-label="title" role="img"></canvas><span v-if="centerLabel" class="chart-center" aria-hidden="true">{{ centerLabel }}</span></div><p v-if="empty" class="chart-empty">Data will appear after the analytics jobs have run.</p></section></template>
<script setup lang="ts">
import { Chart } from 'chart.js/auto'
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
const props = defineProps<{ title: string; eyebrow?: string; config: any; empty?: boolean; centerLabel?: string }>()
const canvas = ref<HTMLCanvasElement>(); let chart: Chart | undefined
function draw(){ if(!canvas.value) return; chart?.destroy(); chart = new Chart(canvas.value, props.config) }
onMounted(draw); watch(()=>props.config,draw,{deep:true}); onBeforeUnmount(()=>chart?.destroy())
</script>
<style scoped>.chart-card{background:rgba(12,12,12,.58);border:1px solid rgba(255,255,255,.14);border-radius:1rem;padding:1.15rem;min-height:300px}.chart-heading{display:flex;justify-content:space-between;gap:1rem;align-items:flex-start}.chart-heading h3{font-size:1.05rem;margin:.18rem 0 1rem}.eyebrow{color:#b8c7d5;text-transform:uppercase;letter-spacing:.12em;font-size:.68rem;margin:0}.canvas-wrap{height:230px;position:relative}.chart-center{align-items:center;color:var(--text);display:flex;font-size:1.65rem;font-weight:800;inset:0;justify-content:center;letter-spacing:-.06em;pointer-events:none;position:absolute}.chart-empty{color:#9ca3af;font-size:.86rem}.chart-empty+*{opacity:.4}</style>
