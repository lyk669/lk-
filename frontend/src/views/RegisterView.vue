<template>
  <div class="register-page">
    <div class="left-panel">
      <div class="book-cover">
        <div class="book-spine"></div>
        <div class="book-title">BOOK</div>
      </div>
    </div>

    <div class="right-panel">
      <el-card class="register-card">
        <template #header>
          <div class="card-header">学生学号注册</div>
        </template>
        <el-form :model="form" label-width="78px">
          <el-form-item label="图书馆">
            <el-select v-model="form.library_id" size="large" placeholder="请选择所属图书馆">
              <el-option
                v-for="lib in libraries"
                :key="lib.id"
                :label="lib.is_main ? `${lib.name}（主馆）` : lib.name"
                :value="lib.id"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="学号">
            <el-input v-model="form.username" size="large" placeholder="请输入学号" />
          </el-form-item>
          <el-form-item label="昵称">
            <el-input v-model="form.full_name" size="large" placeholder="请输入姓名" />
          </el-form-item>
          <el-form-item label="密码">
            <el-input v-model="form.password" type="password" size="large" placeholder="请输入密码" />
          </el-form-item>
          <el-button class="action-btn" type="primary" size="large" @click="submit">注册</el-button>
          <el-button class="action-btn secondary-btn" size="large" @click="$router.push('/login')">
            返回登录
          </el-button>
        </el-form>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from "vue";
import { ElMessage } from "element-plus";
import { useRouter } from "vue-router";
import client from "../api/client";

const router = useRouter();
const libraries = ref([]);
const form = reactive({ library_id: null, username: "", full_name: "", password: "" });

async function loadLibraries() {
  try {
    const { data } = await client.get("/libraries/public");
    libraries.value = Array.isArray(data) ? data : [];
    if (!form.library_id && libraries.value.length > 0) {
      const main = libraries.value.find((x) => x.is_main);
      form.library_id = (main || libraries.value[0]).id;
    }
  } catch {
    libraries.value = [];
  }
}

async function submit() {
  if (!form.library_id) {
    ElMessage.error("请选择所属图书馆");
    return;
  }
  if (!form.username.trim()) {
    ElMessage.error("学号不能为空");
    return;
  }
  try {
    await client.post("/auth/register", { ...form, role: "student" });
    ElMessage.success("注册成功，请登录");
    router.push("/login");
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "注册失败");
  }
}

onMounted(() => {
  loadLibraries().catch(() => {});
});
</script>

<style scoped>
.register-page {
  min-height: 100vh;
  display: grid;
  grid-template-columns: 1.2fr 1fr;
  background: linear-gradient(120deg, #fdf1f6 0%, #fdebf3 45%, #fce5ef 100%);
}

.left-panel,
.right-panel {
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

.register-card {
  width: min(460px, 92%);
}

.card-header {
  font-size: 18px;
  font-weight: 600;
  color: #8a2a5a;
}

.action-btn {
  width: 100%;
  margin-top: 6px;
}

.secondary-btn {
  margin-left: 0;
}

:deep(.el-button--primary) {
  background: linear-gradient(90deg, #ff8abf 0%, #f86dac 100%);
  border: none;
}

@media (max-width: 900px) {
  .register-page {
    grid-template-columns: 1fr;
  }
  .left-panel {
    display: none;
  }
}
</style>
