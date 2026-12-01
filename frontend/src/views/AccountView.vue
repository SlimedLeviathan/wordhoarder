<script setup lang="ts">
import { signOut } from "../components/serverHandler"
import { useRouter } from 'vue-router'

const router = useRouter()

const signOutClickHandler = () => {
    signOut()

    router.push("/login")
}
</script>

<template>
    <div class="account-container">
        <h1>Account</h1>
        <div style="flex: 1;">
            <!-- Insert important account information here -->

            <!-- Logout Button -->
             <button @click="signOutClickHandler" class="btn-signout">Sign Out</button>
        </div>
    </div>

</template>

<!-- stolen from LoginView -->
<style scoped>
.account-container {
  min-height: calc(100vh - 80px); /* 扣除頂部全域導覽列高度 */
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  background: radial-gradient(circle at center, #0a1526 0%, #050b14 100%);
  position: relative;
  width:100vw;
}

.btn-signout {
  background-color: #facc15;
  color: #0f172a;
  border: none;
  padding: 14px;
  font-size: 1rem;
  font-weight: bold;
  border-radius: 10px;
  cursor: pointer;
  margin-top: 10px;
  transition: background-color 0.2s;
}
</style>