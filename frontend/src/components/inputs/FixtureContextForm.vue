<template>
  <div class="fixture">
    <div class="sides">
      <section class="side team-side"><p class="eyebrow">Your side</p><EntityAutocomplete v-model="model.team" label="Team" placeholder="Search team" :items="teamItems" /></section>
      <section class="side opposition-side"><p class="eyebrow">Opposition</p><EntityAutocomplete v-model="model.opposition" label="Opposition" placeholder="Search opposition" :items="teamItems" /></section>
    </div>
    <EntityAutocomplete v-model="model.venue" label="Venue" placeholder="Search venue or city" :items="venueItems.map(item => ({ ...item, detail: item.city }))" />

    <section class="squad" aria-labelledby="squad-heading">
      <header class="squad-header"><div><p class="eyebrow">Eligible squad</p><h3 id="squad-heading">Add the players available for this match</h3><p>Search one player at a time. Recommendations only rank the squad you explicitly choose.</p></div><strong :class="{ complete: model.players.length >= 11 }">{{ model.players.length }} <small>/ 11 minimum</small></strong></header>
      <label class="player-search" for="eligible-player-search">Find and add a player
        <input id="eligible-player-search" v-model="playerQuery" autocomplete="off" placeholder="Start typing a player name" @input="scheduleSearch" @keydown.enter.prevent="addFirst" @keydown.escape="clearResults">
      </label>
      <p v-if="searching" class="search-status" aria-live="polite">Searching canonical players…</p>
      <div v-if="results.length" class="result-list" role="listbox" aria-label="Player search results">
        <button v-for="item in results" :key="item.id" type="button" class="player-card result" :disabled="isSelected(item.id)" @click="add(item)">
          <PlayerIdentity :player="item" /><span class="add-label">{{ isSelected(item.id) ? 'Added' : 'Add' }}</span>
        </button>
      </div>
      <p v-else-if="playerQuery.trim().length >= 2 && !searching" class="search-status">No matching canonical player was found.</p>
      <div v-if="selectedPlayers.length" class="selected-list" aria-live="polite">
        <button v-for="item in selectedPlayers" :key="item.id" type="button" class="player-card selected" @click="remove(item.id)" :aria-label="`Remove ${item.name}`">
          <PlayerIdentity :player="item" /><span class="remove-label">Remove ×</span>
        </button>
      </div>
      <button v-if="model.players.length" type="button" class="clear-squad" @click="clearPlayers">Clear selected players</button>
    </section>
    <p v-if="error" class="error">{{ error }}</p>
  </div>
</template>
<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { players, teams, venues } from '../../services/api'
import EntityAutocomplete from './EntityAutocomplete.vue'
import PlayerIdentity from '../player/PlayerIdentity.vue'

type Player = { id: string; name: string; canonical_name?: string; metadata?: Record<string, string | boolean | null> }
const model = defineModel<{ team: string; opposition: string; venue: string; players: string[] }>({ required: true })
const teamItems = ref<any[]>([]), venueItems = ref<any[]>([]), results = ref<Player[]>([]), error = ref('')
const playerQuery = ref(''), searching = ref(false), selectedById = ref<Record<string, Player>>({})
let searchTimer: number | undefined
const selectedPlayers = computed(() => model.value.players.map(id => selectedById.value[id] ?? { id, name: 'Selected canonical player' }))
function isSelected (id: string) { return model.value.players.includes(id) }
function add (item: Player) { if (!isSelected(item.id)) model.value.players.push(item.id); selectedById.value[item.id] = item; playerQuery.value = ''; results.value = [] }
function remove (id: string) { model.value.players = model.value.players.filter(playerId => playerId !== id) }
function clearPlayers () { model.value.players = []; selectedById.value = {} }
function clearResults () { results.value = [] }
function addFirst () { if (results.value[0]) add(results.value[0]) }
function scheduleSearch () { window.clearTimeout(searchTimer); const query = playerQuery.value.trim(); if (query.length < 2) { results.value = []; return }; searchTimer = window.setTimeout(async () => { searching.value = true; try { results.value = (await players(query)).data.items } catch { error.value = 'Player search is temporarily unavailable.' } finally { searching.value = false } }, 220) }
onMounted(async () => { try { [teamItems.value, venueItems.value] = [(await teams()).data.items, (await venues()).data.items] } catch { error.value = 'Fixture options are unavailable until analytics data has been loaded.' } })
</script>
<style scoped>
.fixture{display:grid;gap:1rem}.sides{display:grid;grid-template-columns:1fr 1fr;gap:1rem}.side{padding:.85rem;border:1px solid #fff2;border-radius:.8rem;background:#0004}.eyebrow{margin:0 0 .5rem;color:#b9cad5;text-transform:uppercase;letter-spacing:.13em;font-size:.65rem}.team-side{box-shadow:inset 3px 0 #60d98c}.opposition-side{box-shadow:inset 3px 0 #a8bed0}.squad{padding:1rem;border:1px solid #fff3;border-radius:.9rem;background:#05050575}.squad-header{display:flex;justify-content:space-between;gap:1rem;align-items:start}.squad-header h3{margin:.1rem 0 .35rem;font-size:1.12rem}.squad-header p:not(.eyebrow){margin:0;max-width:640px;color:#cbd5df;line-height:1.5}.squad-header>strong{white-space:nowrap;padding:.55rem .7rem;border:1px solid #fff3;border-radius:999px;font-size:1.2rem}.squad-header>strong.complete{border-color:#60d98c;color:#75e79c}.squad-header strong small{font-size:.7rem;color:#cbd5df}.player-search{display:grid;gap:.35rem;margin-top:1rem;font-weight:700}.player-search input{width:100%;box-sizing:border-box;padding:.82rem .9rem;color:#fff;background:#060606cc;border:1px solid #fff5;border-radius:.6rem}.player-search input:focus{border-color:#fff;box-shadow:0 0 0 3px #fff2}.search-status{margin:.65rem 0;color:#bac7d0;font-size:.9rem}.result-list,.selected-list{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.65rem;margin-top:.75rem}.player-card{display:flex;align-items:center;gap:.7rem;width:100%;padding:.7rem;text-align:left;color:#fff;background:#111b;border:1px solid #fff3;border-radius:.7rem}.player-card:hover{border-color:#a8bed0;background:#ffffff16}.player-card:disabled{opacity:.6;cursor:default}.player-card.selected{border-left:3px solid #60d98c}.add-label,.remove-label{margin-left:auto;font-size:.75rem;font-weight:800;color:#b9cad5}.remove-label{color:#fecaca}.clear-squad{margin-top:.8rem;padding:0;background:transparent;border:0;color:#cbd5df;text-decoration:underline}.error{margin:0;color:#fca5a5}@media(max-width:700px){.sides,.result-list,.selected-list{grid-template-columns:1fr}.squad-header{flex-direction:column}.squad-header>strong{align-self:flex-start}}
</style>
