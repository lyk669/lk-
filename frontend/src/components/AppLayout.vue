<template>
  <el-container class="app-shell">
    <el-aside width="240px" class="app-aside">
      <div class="brand-title">图书管理系统</div>
      <div class="current-library">
        当前馆区：{{ auth.currentLibrary?.name || "未选择" }}
      </div>
      <el-menu
        :default-active="$route.path"
        class="app-menu"
        router
      >
        <el-menu-item index="/dashboard">系统门户</el-menu-item>
        <el-menu-item index="/libraries">{{ auth.isAdmin ? "图书馆管理" : "查询图书馆" }}</el-menu-item>
        <el-menu-item index="/categories">{{ auth.isAdmin ? "图书类型管理" : "查询图书类型" }}</el-menu-item>
        <el-menu-item index="/books">{{ auth.isAdmin ? "图书管理" : "查询图书" }}</el-menu-item>
        <el-menu-item index="/borrowings">图书借阅</el-menu-item>
        <el-menu-item index="/announcements">{{ auth.isAdmin ? "发布公告" : "查询公告" }}</el-menu-item>
        <el-menu-item v-if="!auth.isAdmin" index="/profile">个人信息</el-menu-item>
        <el-menu-item v-if="auth.isAdmin" index="/users">学生管理</el-menu-item>
        <el-menu-item v-if="auth.isAdmin" index="/reservations">预约处理</el-menu-item>
        <el-menu-item v-if="auth.isAdmin" index="/settings">借阅规则</el-menu-item>
      </el-menu>
    </el-aside>
    <el-container>
      <el-header class="app-header">
        <div class="header-left">
          <div class="hello">欢迎你，{{ auth.user?.full_name }}</div>
          <div class="role">{{ auth.user?.role }}</div>
          <div v-if="!auth.isAdmin" class="credit">信誉分：{{ auth.user?.credit_score ?? "-" }}</div>
          <span class="library-switch-label">馆区：</span>
          <el-select
            v-if="auth.isAdmin"
            v-model="selectedLibraryId"
            size="small"
            style="width: 220px"
            @change="onLibraryChange"
          >
            <el-option
              v-for="lib in auth.libraries"
              :key="lib.id"
              :label="lib.is_main ? `${lib.name}（主馆）` : lib.name"
              :value="lib.id"
            />
          </el-select>
          <span v-else class="student-library-name">{{ auth.currentLibrary?.name || "未选择" }}</span>
        </div>
        <div style="display: flex; gap: 8px">
          <el-badge v-if="!auth.isAdmin && unreadCount > 0" :value="unreadCount" :max="99">
            <el-button plain @click="openMessages">消息</el-button>
          </el-badge>
          <el-button v-else-if="!auth.isAdmin" plain @click="openMessages">消息</el-button>
          <el-button plain @click="goBack">← 返回上一页</el-button>
          <el-button plain @click="logout">退出登录</el-button>
        </div>
      </el-header>
      <el-main>
        <slot />
      </el-main>
    </el-container>
    <el-dialog v-model="messagesVisible" title="我的消息" width="700px">
      <div style="display: flex; justify-content: flex-end; margin-bottom: 8px">
        <el-button size="small" @click="markAllRead">全部标记已读</el-button>
      </div>
      <el-table :data="messages" border v-loading="messagesLoading" max-height="420">
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.is_read ? 'info' : 'danger'">{{ row.is_read ? "已读" : "未读" }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="title" label="标题" width="140" />
        <el-table-column prop="content" label="内容" />
        <el-table-column label="时间" width="180">
          <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </el-container>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import client from "../api/client";
import { useAuthStore } from "../stores/auth";
import { clearRouteHistory, popToPreviousRoute } from "../utils/navigationHistory";

const router = useRouter();
const auth = useAuthStore();
const unreadCount = ref(0);
const messagesVisible = ref(false);
const messagesLoading = ref(false);
const messages = ref([]);
const selectedLibraryId = computed({
  get: () => auth.currentLibraryId,
  set: (v) => auth.setCurrentLibrary(v),
});

function logout() {
  auth.logout();
  clearRouteHistory();
  router.push("/login");
}

function goBack() {
  const ev = new CustomEvent("app-back", { cancelable: true });
  window.dispatchEvent(ev);
  if (ev.defaultPrevented) return;
  const previous = popToPreviousRoute();
  if (previous) {
    router.push(previous);
    return;
  }
  router.push("/dashboard");
}

onMounted(() => {
  auth.refreshProfile().catch(() => {
    // 失败时由拦截器处理
  });
  auth.initLibraryContext().catch(() => {});
  loadUnreadCount().catch(() => {});
});

function onLibraryChange() {
  // 当前页面数据需要刷新，交给各页面的 watch / 手动刷新按钮
}

function formatTime(value) {
  if (!value) return "-";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return String(value);
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(
    d.getMinutes()
  )}:${pad(d.getSeconds())}`;
}

async function loadUnreadCount() {
  if (!auth.isLoggedIn || auth.isAdmin) return;
  const { data } = await client.get("/notifications/unread-count");
  unreadCount.value = Number(data?.unread_count || 0);
}

async function openMessages() {
  messagesVisible.value = true;
  messagesLoading.value = true;
  try {
    const { data } = await client.get("/notifications");
    messages.value = Array.isArray(data) ? data : [];
  } finally {
    messagesLoading.value = false;
  }
}

async function markAllRead() {
  await client.post("/notifications/read-all");
  await openMessages();
  await loadUnreadCount();
}
</script>

<style scoped>
.app-shell {
  min-height: 100vh;
}

.app-aside {
  color: #8a2a5a;
  background: linear-gradient(180deg, #fdf1f6 0%, #fdebf3 55%, #fce5ef 100%);
  box-shadow: 10px 0 30px rgba(170, 75, 126, 0.12);
}

.brand-title {
  padding: 22px 18px 16px;
  font-size: 22px;
  font-weight: 800;
  letter-spacing: 1px;
  text-transform: uppercase;
  color: #8a2a5a;
  text-shadow: 0 1px 0 rgba(255, 255, 255, 0.7);
}

.current-library {
  margin: 0 16px 12px;
  padding: 8px 10px;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.65);
  border: 1px solid rgba(177, 58, 118, 0.2);
  color: #8a2a5a;
  font-size: 13px;
  font-weight: 600;
}

.app-menu {
  background: transparent;
  border-right: none;
}

:deep(.app-menu .el-menu-item) {
  height: 54px;
  font-size: 18px;
  font-weight: 700;
  color: rgba(138, 42, 90, 0.9);
  text-transform: uppercase;
}

:deep(.app-menu .el-menu-item:hover) {
  background: rgba(255, 255, 255, 0.55);
}

:deep(.app-menu .el-menu-item.is-active) {
  background: rgba(255, 255, 255, 0.72);
  color: #8a2a5a;
}

.app-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: rgba(255, 255, 255, 0.8);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid #f3e3ec;
}

.header-left {
  display: flex;
  align-items: baseline;
  gap: 10px;
}

.hello {
  font-weight: 800;
  color: #8a2a5a;
}

.role {
  font-size: 12px;
  padding: 2px 10px;
  border-radius: 999px;
  background: #fff1f7;
  color: #b13a76;
  border: 1px solid #ffd0e3;
  text-transform: uppercase;
}

.credit {
  font-size: 12px;
  padding: 2px 10px;
  border-radius: 999px;
  background: #fff7d6;
  color: #9a6a00;
  border: 1px solid #ffe58f;
}

.library-switch-label {
  font-size: 12px;
  color: #7a4a65;
}

.student-library-name {
  font-size: 13px;
  color: #8a2a5a;
  font-weight: 600;
}
</style>
