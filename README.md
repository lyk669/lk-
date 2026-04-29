# 图书管理系统（Flask + Vue3 + MySQL）

本项目是一个**前后端分离**的图书管理系统，覆盖管理员端与学生端的完整业务闭环：从馆区/分类/图书管理，到借阅/预约/归还与借阅规则配置，并支持信誉分与站内消息通知。

## 功能概览

### 账号与权限
- **JWT 登录鉴权**：基于 Token 的接口访问控制
- **角色权限**：管理员 / 学生（页面菜单与接口权限均按角色限制）
- **学生绑定馆区**：学生注册必须选择所属图书馆，登录后自动锁定在该馆区
- **个人信息**：学生可查看/修改资料与修改密码，展示信誉分

### 多馆区（图书馆）
- **馆区管理**：新增/编辑/删除馆区，支持设为**主馆**
- **馆区切换**：管理员可全局切换“当前馆区”，图书/公告/借阅等数据随之变化
- **默认主馆**：登录后默认进入主馆（如已选择且有效则保持）
- **数据隔离**：借阅规则、学生用户、分类展示、借阅统计均按馆区隔离

### 图书与库存
- **图书管理/查询**：书名/作者、ISBN、分类关键字检索
- **库存字段**：库存总数 / 当前可借（管理员可一键 +1 / -1 调整）
- **馆内位置**：支持维护如“3楼西”等位置描述
- **封面上传与预览**：管理员上传封面，列表展示封面缩略图

### 分类与公告
- **图书类型管理**：搜索、数量统计、创建时间、点击行查看该类图书详情
- **公告发布与查询**：列表点击行弹窗查看公告详情（管理员可编辑/删除）

### 借阅、预约与信誉分
- **借阅/归还**：完整借阅流程，包含到期时间、状态标签（借阅中/逾期/已归还）
- **角色化归还**：学生端已移除“归还”入口，归还由管理员端统一处理
- **续借**：未逾期可续借，每条借阅最多 1 次
- **预约队列**：库存不足自动加入预约，并提示预计最早归还时间/数量
- **逾期扣分**：按“逾期每日扣分”计算，单次扣分上限 30，扣分记录落到借阅记录中
- **同时借阅上限**：支持配置“每人同时最多可借（本）”，并按馆区独立计算
- **借阅规则确认弹窗**：学生点击借阅/预约前会先看到规则说明并确认
- **管理员预约工作台**：支持对待处理预约进行批量/单条“通过/拒绝”，并向学生发送预约结果消息
- **自动通知取书**：当图书归还/入库导致库存可借时，系统会自动通知预约成功队列中的学生“可以取书”
- **学生站内消息**：学生可通过“消息”查看系统通知与未读数量

### 借阅规则（可配置）
- **借书期限（天）**
- **逾期每日扣分**
- **每人同时最多可借（本）**
- **馆区独立配置**：每个馆区维护自己的规则参数

### 报表与看板
- **管理员门户看板**：图书总数、学生总数、在借、逾期、预约队列、TOP5 借阅榜
- **借阅排行榜**：支持 7/30 天时间范围统计
- **Excel 报表导出**：总览 + 排行 + 明细借阅记录（多 Sheet）
- **预约队列可视化**：在“预约处理”模块查看并处理预约（含队内序号与状态）
- **用户管理批量操作**：支持批量开借/禁借/停用学生账号

## 目录结构

```text
backend/    Flask API（含数据库模型、迁移、路由）
frontend/   Vue3 + Vite + Element Plus 前端
```

## 环境要求
- **Python**：3.10+（建议）
- **Node.js**：18+（建议）
- **MySQL**：8.x（建议）

## 后端启动（Windows 示例）

### 1）创建数据库

```sql
CREATE DATABASE library_system DEFAULT CHARACTER SET utf8mb4;
```

### 2）配置环境变量
- 复制 `backend/.env.example` 为 `backend/.env`
- 按你本地 MySQL 修改连接信息（库名/账号/密码/端口）

### 3）安装依赖 & 数据库迁移 & 初始化数据

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# 首次初始化数据库（仅第一次需要）
flask db init

# 生成迁移并升级
flask db migrate -m "init schema"
flask db upgrade

# 初始化种子数据（会创建主馆与默认账号等）
python seed.py

# 启动后端
python run.py
```

后端默认地址：`http://127.0.0.1:5000`

> 如果你之前已建库，新增字段后请重新执行：`flask db migrate` + `flask db upgrade`。

## 前端启动

```bash
cd frontend
npm install
npm run dev
```

前端默认地址：`http://127.0.0.1:5173`

## 默认账号（seed）
- **管理员**：`admin` / `admin123`
- **学生**：`student1` / `student123`

> 登录页不会预填账号密码，避免他人“蹲守”泄露风险。

## 常用接口（节选）
- `POST /api/books/<book_id>/cover`：上传封面（multipart/form-data，字段名 `file`）
- `POST /api/books/<book_id>/stock-adjust`：库存调整（管理员）
- `GET/POST/PUT/DELETE /api/categories`：类型管理（学生可查，管理员可增改删）
- `GET/POST/PUT/DELETE /api/libraries`：馆区管理/查询
- `GET /api/libraries/public`：公开获取馆区（注册页使用）
- `POST /api/libraries/<library_id>/set-main`：设为主馆（管理员）
- `GET/PUT /api/settings?library_id=<id>`：按馆区读取/保存借阅规则（保存需管理员）
- `POST /api/borrowings/borrow`：借阅/预约（学生）
- `POST /api/borrowings/<borrowing_id>/return`：归还
- `POST /api/borrowings/<borrowing_id>/renew`：续借（学生）
- `POST /api/borrowings/batch-return`：批量归还（管理员）
- `GET/POST/PUT/DELETE /api/announcements`：公告发布/查询
- `GET /api/notifications`：学生站内消息列表（登录后）
- `GET /api/notifications/unread-count`：未读消息数量
- `POST /api/notifications/read-all`：全部标记已读
- `POST /api/dashboard/reservation-queue/<reservation_id>/approve`：预约通过（管理员）
- `POST /api/dashboard/reservation-queue/<reservation_id>/reject`：预约拒绝（管理员）
- `POST /api/dashboard/reservation-queue/batch-approve`：预约批量通过（管理员）
- `POST /api/dashboard/reservation-queue/batch-reject`：预约批量拒绝（管理员）
- `POST /api/users/batch-update`：批量更新学生状态/借阅权限（管理员）

## 截图清单

> 说明：**功能展示截图以“系统前端页面”为主**，辅以少量“运行证明/接口交互”截图即可。

### A. 功能展示（必选，建议 10–14 张）
- **登录页**：登录入口（不预填账号密码）

![登录页](docs/images/login-page.png)

- **注册页（学生）**：学号注册与校验提示

![注册页（学生）](docs/images/register-page.png)

- **系统门户/首页**：入口卡片或导航总览

![系统门户/首页](docs/images/home-page.png)

- **馆区切换**：顶部选择馆区 + 切换前后列表变化（对比 2 张或 1 张含切换）

![馆区切换](docs/images/library-switch.png)

- **图书查询/图书管理列表**：封面、ISBN、库存总数/可借、馆内位置、库存状态标签

![图书查询/图书管理列表](docs/images/books-search.png)

- **图书搜索与筛选**：ISBN/分类关键字、学生“只看可借/最少可借数量”

![学生图书查询](docs/images/student-books-search.png)

- **新增/编辑图书弹窗（管理员）**：封面上传预览 + 出版社 + 库存 + 馆内位置 + 所属馆区

![新增/编辑图书弹窗（管理员）](docs/images/edit-book.png)

![新增图书（封面上传/插入图片）](docs/images/add-book-cover.png)

- **借阅规则页面（管理员）**：借期/逾期扣分/同时最多可借（3 项）

![借阅规则页面（管理员）](docs/images/borrowing-rules.png)

- **借阅列表（学生）**：到期时间、状态筛选、续借按钮

![学生图书借阅](docs/images/student-book-borrow.png)

- **借阅列表（管理员）**：按学号/姓名检索学生借阅记录、显示学生信誉分

![借阅列表（管理员端）](docs/images/admin-borrowings.png)

- **预约处理（管理员）**：预约工作台中对待处理预约进行“通过/拒绝”（含拒绝原因）

![预约处理（管理员端）](docs/images/admin-reservations.png)

- **自动通知取书（学生消息）**：归还/入库后学生端“消息”收到“可以取书了/预约结果”

![学生端预约信息通知](docs/images/student-reservation-notice.png)

- **图书类型页面**：类型列表 + 点击行显示该分类下图书详情（你截图这种很合适）

![学生图书类型查询](docs/images/student-category-query.png)

- **公告页面**：公告列表 + 点击行弹出“公告详情”弹窗

![发布公告](docs/images/announcement-publish.png)

![学生查阅公告](docs/images/student-announcements.png)

- **个人信息页面（学生）**：查看学号、姓名、联系方式、信誉分并可修改密码

![学生个人信息](docs/images/student-profile.png)

- **用户管理（管理员）**：用户列表 + 学生详情弹窗（包含借阅历史）

![学生管理](docs/images/student-management.png)

### B. 运行证明（建议 2–4 张）
- **后端启动成功**：

终端运行 `python run.py`，无报错并可看到请求日志

![后端运行成功](docs/images/backend-running.png)

- **前端启动成功**：终端运行 `npm run dev`，显示本地访问地址

![前端运行成功](docs/images/frontend-running.png)

