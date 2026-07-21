<template>
  <div class="search">
    <label class="sr-only" for="global-search">Search players or venues</label>
    <input id="global-search" ref="input" v-model="query" autocomplete="off" placeholder="Search players or venues" role="combobox" :aria-expanded="Boolean(options.length)" aria-controls="search-results" @input="schedule" @keydown.down.prevent="move(1)" @keydown.up.prevent="move(-1)" @keydown.enter.prevent="choose(active)" @keydown.escape="close" />
    <p v-if="loading" aria-live="polite">Searching…</p>
    <div v-if="results && query.length >= 2" id="search-results" class="results" role="listbox">
      <button v-for="(item, index) in options" :key="`${item.type}-${item.id}`" :class="{ active: index === active, player: item.type === 'Player' }" role="option" :aria-selected="index === active" @mousedown.prevent="choose(index)">
        <PlayerIdentity v-if="item.type === 'Player'" :player="item" />
        <span v-else><b>{{ item.name }}</b><small>Venue</small></span>
        <em>{{ item.type }}</em>
      </button>
      <p v-if="!results.players.length && !results.venues.length">No matching public analytics yet.</p>
    </div>
    <p v-if="error" class="error">{{ error }}</p>
  </div>
</template>
<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { search } from '../../services/api'
import PlayerIdentity from '../player/PlayerIdentity.vue'
const query = ref(''), results = ref<any>(), loading = ref(false), error = ref(''), active = ref(-1)
const router = useRouter()
const options = computed(() => results.value ? [...results.value.players.map((item: any) => ({ ...item, type: 'Player', path: `/player/${item.id}` })), ...results.value.venues.map((item: any) => ({ ...item, type: 'Venue', path: `/venue/${item.id}` }))] : [])
let timer: number | undefined
function close () { results.value = undefined; active.value = -1 }
function move (direction: number) { if (!options.value.length) return; active.value = (active.value + direction + options.value.length) % options.value.length }
function choose (index: number) { const option = options.value[index]; if (!option) return; router.push(option.path); close() }
function schedule () { window.clearTimeout(timer); active.value = -1; if (query.value.trim().length < 2) { results.value = undefined; return }; timer = window.setTimeout(async () => { loading.value = true; error.value = ''; try { results.value = (await search(query.value.trim())).data } catch { error.value = 'Search is temporarily unavailable.' } finally { loading.value = false } }, 250) }
</script>
<style scoped>.search{position:relative;max-width:38rem;margin:0 auto}.search input{width:100%;box-sizing:border-box;padding:.9rem 1rem;border-radius:999px;border:1px solid rgba(255,255,255,.35);background:rgba(0,0,0,.48);color:#fff}.results{position:absolute;z-index:12;width:100%;margin-top:.5rem;padding:.45rem;background:#101010ee;backdrop-filter:blur(12px);border:1px solid rgba(255,255,255,.2);border-radius:.75rem;box-shadow:0 16px 38px #0008}.results button{display:flex;align-items:center;gap:.75rem;width:100%;padding:.7rem;text-align:left;background:transparent;color:#e2e8f0;border:0;border-radius:.45rem}.results button>span:not(.identity){display:grid;gap:.12rem}.results button small{color:#bfcbd4}.results button em{margin-left:auto;color:#aab9c5;font-size:.65rem;font-style:normal;text-transform:uppercase;letter-spacing:.1em}.results button:hover,.results button.active{background:#ffffff18}.error{color:#fca5a5}.sr-only{position:absolute;clip:rect(0,0,0,0)}</style>
