<template>
  <div class="login-page">
    <div class="login-left">
      <div class="brand-panel">
        <div class="book-cover">
          <div class="book-spine"></div>
          <div class="book-title">BOOK</div>
        </div>
      </div>
    </div>
    <div class="login-right">
      <el-card class="login-card">
        <template #header>
          <div class="card-header">系统登录</div>
        </template>
        <el-form :model="form" label-width="72px" @submit.prevent>
          <el-form-item label="账号">
            <el-input v-model="form.username" placeholder="请输入账号" size="large" />
          </el-form-item>
          <el-form-item label="密码">
            <el-input
              v-model="form.password"
              type="password"
              placeholder="admin123"
              size="large"
            />
          </el-form-item>
          <el-button class="login-btn" type="primary" size="large" @click="onLogin">
            登录
          </el-button>
          <el-button class="login-btn" plain size="large" @click="toRegister">学生注册</el-button>
        </el-form>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { reactive } from "vue";
import { ElMessage } from "element-plus";
import { useRouter } from "vue-router";
import { useAuthStore } from "../stores/auth";

const router = useRouter();
const auth = useAuthStore();

const form = reactive({
  username: "",
  password: "",
});

async function onLogin() {
  try {
    await auth.login(form);
    ElMessage.success("登录成功");
    router.push("/dashboard");
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "登录失败");
  }
}

function toRegister() {
  router.push("/register");
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: grid;
  grid-template-columns: 1.1fr 1fr;
  background: linear-gradient(120deg, #fdf1f6 0%, #fdebf3 45%, #fce5ef 100%);
}

.login-left,
.login-right {
  display: flex;
  align-items: center;
  justify-content: center;
}

.login-left {
  padding: 32px;
}

.brand-panel {
  width: min(680px, 90%);
  min-height: 360px;
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.42);
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.55);
  padding: 56px 52px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.book-cover {
  position: relative;
  width: 260px;
  height: 190px;
  border-radius: 14px;
  transform: rotate(-20deg);
  background: linear-gradient(135deg, #ffb7d5 0%, #ff8ebf 55%, #f86dac 100%);
  box-shadow: -14px 18px 28px rgba(170, 75, 126, 0.32);
}

.book-spine {
  position: absolute;
  left: -16px;
  top: 12px;
  width: 20px;
  height: 166px;
  border-radius: 10px 0 0 10px;
  background: linear-gradient(180deg, #ff85bb 0%, #e7549a 100%);
}

.book-title {
  position: absolute;
  top: 58px;
  left: 72px;
  font-size: 50px;
  font-weight: 700;
  letter-spacing: 1px;
  color: #652346;
}

.login-card {
  width: min(660px, 92%);
  border-radius: 20px;
  box-shadow: 0 16px 36px rgba(170, 75, 126, 0.2);
  border: 1px solid #f6d8e8;
}

.card-header {
  font-size: 28px;
  font-weight: 600;
  padding: 8px 6px 4px;
  color: #8a2a5a;
}

.login-btn {
  width: 100%;
  margin-top: 6px;
  height: 46px;
  font-size: 17px;
}

:deep(.el-input__wrapper) {
  border-radius: 10px;
}

:deep(.el-button--primary) {
  background: linear-gradient(90deg, #ff8abf 0%, #f86dac 100%);
  border: none;
}

@media (max-width: 900px) {
  .login-page {
    grid-template-columns: 1fr;
  }

  .login-left {
    display: none;
  }

  .login-card {
    width: min(560px, 94%);
  }
}
</style>
