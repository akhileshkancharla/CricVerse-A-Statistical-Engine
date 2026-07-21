import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'
import PlayerView from '../views/PlayerView.vue'
import VenueView from '../views/VenueView.vue'
import TacticalView from '../views/TacticalView.vue'
import ClaimTesterView from '../views/ClaimTesterView.vue'
import FantasyView from '../views/FantasyView.vue'
import PrmView from '../views/PrmView.vue'
export default createRouter({ history: createWebHistory(), routes: [{path:'/',component:HomeView},{path:'/player/:id?',component:PlayerView},{path:'/prm',component:PrmView},{path:'/venue/:id?',component:VenueView},{path:'/tactical',component:TacticalView},{path:'/claim',component:ClaimTesterView},{path:'/fantasy',component:FantasyView}] })
