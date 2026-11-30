import { createApp } from 'vue'
import App from './App.vue'
import router from './router' // 1. 確保有引入 router 資料夾下的 index.ts

createApp(App).use(router).mount('#app')

const app = createApp(App)

app.use(router) // 2. 必須在 mount 之前使用 use(router) 註冊！

app.mount('#app') // 3. 最後才能掛載到網頁上

