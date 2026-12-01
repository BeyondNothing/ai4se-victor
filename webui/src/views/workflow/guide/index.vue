<script lang="ts" setup>
import { Page } from '@vben/common-ui';
import { IconifyIcon } from '@vben/icons';

import { Button, Card, Tag } from 'ant-design-vue';
import { useRouter } from 'vue-router';

const router = useRouter();

/** 流水线节点：与 README §4.2 保持一致 */
const NODES = [
  {
    name: '需求分析与澄清',
    note: '先别急着写代码。和 AI 一轮轮把"要做什么"问清楚，含糊的地方当场决策，最后落成 01-requirements.md',
  },
  {
    name: '制定计划 + 设计用例',
    note: '两条线同时跑：一条想"怎么实现"，一条想"怎么验证"，产出 02-plan.md 与 02-test-cases.md',
  },
  {
    name: '计划评审',
    note: '换个视角挑毛病：范围有没有膨胀、接口是否合理、里程碑是否现实',
  },
  {
    name: '任务拆分',
    note: '把计划拆成一条条能直接上手的任务，每个任务带可验证的完成标准',
  },
  {
    name: '技术方案设计',
    note: '动手前先定死：领域里有哪些概念、叫什么名字、表结构长什么样（完整 DDL）、用什么模型落地',
  },
  {
    name: 'API 设计',
    note: '前后端各写各的约定：接口清单、请求响应字段、错误码。写完不用再互相问',
  },
  {
    name: '代码实现',
    note: '照着方案和契约写代码。这个节点只写生产代码，测试交给下一步',
  },
  {
    name: '测试自验证',
    note: '按用例一条条跑，单元 / API / E2E 分层执行，最后给出发布置信度',
  },
  {
    name: 'AI 代码评审',
    note: '从风格、安全、整洁度再审一遍，挑出容易被忽略的坑',
  },
  {
    name: '提交代码',
    note: '按规范整理提交信息。docs 产物不会进版本库',
  },
];

/** 三步上手 */
const STEPS = [
  {
    icon: 'lucide:folder-plus',
    title: '第一步：接上你的代码',
    desc: '新建项目，绑定业务工程根目录。Victor 不改你的工程结构，只在里面的 docs/ 下读写文档，代码改动由 AI 在你眼皮底下完成。',
  },
  {
    icon: 'lucide:list-todo',
    title: '第二步：说清要做什么',
    desc: '一个任务对应一个需求。把需求粘进去，或者选一份已有 PRD。任务名会成为产出目录名，所以创建后锁定不给改。',
  },
  {
    icon: 'lucide:play',
    title: '第三步：坐下来看它跑',
    desc: '点执行。需要你做决定的地方，会在 Warp 窗口里开个会话等你；机械性的活自己跑完。进度、卡点、产物都在页面上，也能推到飞书群里。',
  },
];

/** 常见疑问 */
const FAQ = [
  {
    q: '产物存在哪里？',
    a: '全部在业务工程的 docs/<任务名>/ 下，和 CLI 跑法完全一致。操作台自身状态在 .dev-workflow/web-ui/，已 gitignore。',
  },
  {
    q: '为什么每个节点都要重启 CLI？',
    a: '节点之间不共享 AI 会话，上下文只靠 docs/ 里的 Markdown 传递。好处是单节点失败可以单独重跑，不会污染其他阶段。',
  },
  {
    q: '卡住或中断了怎么办？',
    a: '在流水线上选中节点，点「从此续跑」从该节点继续；或直接点页面顶部的一键重试。不会删已有产物。',
  },
  {
    q: '改了需求会怎样？',
    a: '已有产物时修改需求，执行按钮会变成红色的「全新重跑」——表示会清空产物从头执行。想保留产物请先改回原内容。',
  },
];

function goWorkbench() {
  router.push('/workbench');
}

function goNewProject() {
  router.push({ path: '/workbench', query: { new: '1' } });
}
</script>

<template>
  <Page auto-content-height content-class="p-0">
    <div class="doc-page">
      <!-- 头部：一句话说清是什么 -->
      <header class="doc-hero">
        <div class="flex items-center gap-3">
          <span class="doc-logo">
            <IconifyIcon icon="lucide:trophy" />
          </span>
          <div>
            <h1 class="doc-title">AI4SE Victor</h1>
            <p class="doc-subtitle">把需求变成可评审代码的工程化流水线</p>
          </div>
        </div>

        <p class="doc-lead">
          写代码之前，先想清楚要做什么、怎么做、怎么验证。<strong>这不是流程洁癖，是省返工。</strong>
          大多数人跳过方案直接写，写到一半才发现表结构不对、接口对不上，然后推倒重来。
        </p>
        <p class="doc-lead">
          Victor 把这套思考过程固化成 11 个节点，每个节点由 AI 完成，但
          <strong>节点之间不共享会话</strong>——上下文只通过
          <code>docs/</code> 里的 Markdown 传递。这样每一步都能停下来由你拍板，失败了也能从断点重跑，不用从头再来。
        </p>

        <div class="mt-4 flex flex-wrap gap-2">
          <Button type="primary" @click="goNewProject">
            <IconifyIcon class="mr-1.5" icon="lucide:folder-plus" />
            新建项目开始
          </Button>
          <Button @click="goWorkbench">
            <IconifyIcon class="mr-1.5" icon="lucide:arrow-right" />
            直接进入操作台
          </Button>
        </div>
      </header>

      <!-- 它解决什么问题 -->
      <section class="doc-section">
        <h2 class="doc-h2">
          <IconifyIcon icon="lucide:target" />
          为什么需要它
        </h2>
        <div class="grid gap-3 md:grid-cols-3">
          <Card size="small">
            <div class="text-sm font-medium">需求不会越聊越糊</div>
            <p class="doc-text">
              人工协作时，需求散在聊天记录、口头结论、几版 PRD 里。两周后再问"当初为什么这么定"，
              谁也说不清。Victor 把每次决策固化进 <code>01-requirements.md</code>，随时能翻。
            </p>
          </Card>
          <Card size="small">
            <div class="text-sm font-medium">方案不会跳过</div>
            <p class="doc-text">
              "先写起来再说"是最贵的习惯。这里用程序卡住：没出技术方案（含 DDL）、没有 API 契约，
              代码实现节点根本进不去。不是靠自觉，是门禁直接把路堵死。
            </p>
          </Card>
          <Card size="small">
            <div class="text-sm font-medium">失败不用从头来</div>
            <p class="doc-text">
              第 8 步挂了，只重跑第 8 步。产物都在磁盘上，AI 会话丢了也不影响——
              下一轮读文档就能接着干。这在跑长流程时能省掉大半天。
            </p>
          </Card>
        </div>
      </section>

      <!-- 流水线 -->
      <section class="doc-section">
        <h2 class="doc-h2">
          <IconifyIcon icon="lucide:workflow" />
          11 个节点，从一句话到可提交的代码
        </h2>
        <div class="node-list">
          <div v-for="(node, i) in NODES" :key="node.name" class="node-item">
            <span class="node-index">{{ i + 1 }}</span>
            <div class="min-w-0">
              <div class="text-sm font-medium">{{ node.name }}</div>
              <div class="doc-text">{{ node.note }}</div>
            </div>
          </div>
        </div>
        <p class="doc-note">
          任何一道门禁没过，流程就停在 END 等你。<strong>这是设计，不是故障</strong>——
          处理完再续跑，不会重复消耗已完成的部分。
        </p>
      </section>

      <!-- 三步上手 -->
      <section class="doc-section">
        <h2 class="doc-h2">
          <IconifyIcon icon="lucide:rocket" />
          怎么开始
        </h2>
        <div class="grid gap-3 md:grid-cols-3">
          <Card v-for="(step, i) in STEPS" :key="step.title" size="small">
            <div class="mb-1 flex items-center gap-2">
              <span class="step-index">{{ i + 1 }}</span>
              <span class="text-sm font-medium">{{ step.title }}</span>
            </div>
            <p class="doc-text">{{ step.desc }}</p>
          </Card>
        </div>
      </section>

      <!-- 各页面做什么 -->
      <section class="doc-section">
        <h2 class="doc-h2">
          <IconifyIcon icon="lucide:layout-grid" />
          各页面做什么
        </h2>
        <div class="page-table">
          <div class="page-row page-row--head">
            <span>菜单</span>
            <span>用途</span>
          </div>
          <div class="page-row">
            <span class="font-medium">操作台</span>
            <span class="doc-text">选项目 / 任务、启动运行、看流水线与产物（主战场）</span>
          </div>
          <div class="page-row">
            <span class="font-medium">任务看板</span>
            <span class="doc-text">跨项目进度总览，一眼看出谁卡住、跑到第几个节点</span>
          </div>
          <div class="page-row">
            <span class="font-medium">规则目录</span>
            <span class="doc-text">管理各节点的项目规范，绑定给项目后自动注入 prompt</span>
          </div>
          <div class="page-row">
            <span class="font-medium">运行指标</span>
            <span class="doc-text">近几日耗时、失败率、最常卡住的节点</span>
          </div>
          <div class="page-row">
            <span class="font-medium">系统设置</span>
            <span class="doc-text">默认工具、飞书通知、MCP / Skill 连通探测</span>
          </div>
          <div class="page-row">
            <span class="font-medium">系统说明</span>
            <span class="doc-text">就是本页</span>
          </div>
        </div>
      </section>

      <!-- 常见疑问 -->
      <section class="doc-section">
        <h2 class="doc-h2">
          <IconifyIcon icon="lucide:help-circle" />
          常见疑问
        </h2>
        <div class="flex flex-col gap-2">
          <div v-for="item in FAQ" :key="item.q" class="faq-item">
            <div class="text-sm font-medium">{{ item.q }}</div>
            <p class="doc-text mt-1">{{ item.a }}</p>
          </div>
        </div>
      </section>

      <!-- 技术栈 -->
      <section class="doc-section">
        <h2 class="doc-h2">
          <IconifyIcon icon="lucide:layers" />
          技术栈
        </h2>

        <div class="stack-group">
          <div class="stack-label">编排引擎（Python）</div>
          <div class="stack-items">
            <div class="stack-item">
              <code>LangGraph</code>
              <span>状态机式图编排。节点、边、条件跳转都在代码里固定，YAML 只配参数不改拓扑</span>
            </div>
            <div class="stack-item">
              <code>PyYAML</code>
              <span>读取 workflow.yaml / ai-rules.yaml，业务侧配置覆盖引擎默认值</span>
            </div>
            <div class="stack-item">
              <code>python-dotenv</code>
              <span>加载 .env，避免把密钥写进代码</span>
            </div>
          </div>
          <p class="doc-note">
            引擎本身<strong>不依赖任何 LLM SDK</strong>——AI 能力全部来自外部 CLI 子进程
            （omp / Cursor / Claude / Codex）。换工具只改配置，不动引擎。
          </p>
        </div>

        <div class="stack-group">
          <div class="stack-label">Web 服务（Python 标准库）</div>
          <div class="stack-items">
            <div class="stack-item">
              <code>http.server</code>
              <span>手写 HTTP 服务，无 Flask / FastAPI 依赖。托管前端静态文件 + 提供 /api/* 接口</span>
            </div>
            <div class="stack-item">
              <code>threading</code>
              <span>每个 run 一个工作线程，配项目级锁防止同项目并发跑</span>
            </div>
            <div class="stack-item">
              <code>SSE</code>
              <span>实时推送运行事件到前端，日志和节点状态不用轮询</span>
            </div>
            <div class="stack-item">
              <code>JSON 文件</code>
              <span>状态持久化在 .dev-workflow/web-ui/，无需数据库</span>
            </div>
          </div>
        </div>

        <div class="stack-group">
          <div class="stack-label">前端</div>
          <div class="stack-items">
            <div class="stack-item">
              <code>Vue 3.5</code>
              <span>组合式 API（<code>&lt;script setup&gt;</code>），TypeScript 全程类型约束</span>
            </div>
            <div class="stack-item">
              <code>Vben Admin</code>
              <span>基于 Vue3 的中后台框架，提供布局、路由、权限、主题等骨架</span>
            </div>
            <div class="stack-item">
              <code>Ant Design Vue 4</code>
              <span>组件库：表格、表单、弹窗、时间线、进度环</span>
            </div>
            <div class="stack-item">
              <code>Pinia + Vue Router</code>
              <span>状态管理与路由（hash 模式）</span>
            </div>
            <div class="stack-item">
              <code>Vite</code>
              <span>构建工具，产物由 Python 直接托管，不需要 Node 常驻</span>
            </div>
          </div>
        </div>

        <div class="stack-group">
          <div class="stack-label">文档渲染</div>
          <div class="stack-items">
            <div class="stack-item">
              <code>marked</code>
              <span>Markdown 解析，开 GFM 支持表格、任务列表</span>
            </div>
            <div class="stack-item">
              <code>highlight.js</code>
              <span>代码块语法高亮，用 lib/common 控制体积</span>
            </div>
            <div class="stack-item">
              <code>mermaid</code>
              <span>流程图 / 时序图渲染成 SVG，按需加载（1.5MB 不首屏下载）</span>
            </div>
            <div class="stack-item">
              <code>DOMPurify</code>
              <span>对渲染结果做 XSS 清洗，防止文档里混入恶意脚本</span>
            </div>
          </div>
        </div>
      </section>

      <!-- 环境要求 -->
      <section class="doc-section">
        <h2 class="doc-h2">
          <IconifyIcon icon="lucide:cpu" />
          环境要求
        </h2>
        <div class="flex flex-wrap items-center gap-2">
          <Tag>Python 3.10+</Tag>
          <Tag>Node 20+</Tag>
          <Tag>pnpm</Tag>
          <Tag color="blue">omp / Cursor / Claude 等 AI CLI（至少一个，需已登录）</Tag>
        </div>
        <p class="doc-note mt-2">
          macOS 上交互节点经 Warp 执行。若业务工程放在 Downloads / Desktop / Documents，需给 Warp 和 omp
          开启完全磁盘访问。
        </p>
      </section>

      <footer class="doc-footer">
        更多细节见仓库中的
        <code>README.md</code>
        （引擎与流水线设计）与
        <code>WEB_UI.md</code>
        （操作台完整用法）。
      </footer>
    </div>
  </Page>
</template>

<style scoped>
.doc-page {
  max-width: 960px;
  margin: 0 auto;
  padding: 24px 28px 48px;
}

.doc-hero {
  padding-bottom: 20px;
  border-bottom: 1px solid hsl(var(--border) / 60%);
}

.doc-logo {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 44px;
  height: 44px;
  border-radius: 12px;
  background: hsl(var(--primary) / 12%);
  color: hsl(var(--primary));
}

.doc-logo :deep(svg) {
  width: 24px;
  height: 24px;
}

.doc-title {
  margin: 0;
  font-size: 22px;
  font-weight: 700;
  letter-spacing: -0.01em;
}

.doc-subtitle {
  margin: 2px 0 0;
  font-size: 12.5px;
  opacity: 0.5;
}

.doc-lead {
  margin: 16px 0 0;
  font-size: 13.5px;
  line-height: 1.8;
  opacity: 0.8;
}

.doc-section {
  margin-top: 32px;
}

.doc-h2 {
  display: flex;
  align-items: center;
  gap: 7px;
  margin: 0 0 12px;
  font-size: 15px;
  font-weight: 600;
}

.doc-h2 :deep(svg) {
  width: 16px;
  height: 16px;
  opacity: 0.5;
}

.doc-text {
  margin: 0;
  font-size: 12.5px;
  line-height: 1.7;
  opacity: 0.62;
}

.doc-note {
  margin: 10px 0 0;
  padding-left: 10px;
  border-left: 2px solid hsl(var(--border));
  font-size: 12px;
  line-height: 1.7;
  opacity: 0.5;
}

/* 节点列表 */
.node-list {
  display: flex;
  flex-direction: column;
  gap: 1px;
  overflow: hidden;
  border: 1px solid hsl(var(--border) / 60%);
  border-radius: 8px;
}

.node-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 9px 12px;
  background: hsl(var(--card));
}

.node-item + .node-item {
  border-top: 1px solid hsl(var(--border) / 35%);
}

.node-index {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: hsl(var(--muted) / 70%);
  font-size: 10.5px;
  font-variant-numeric: tabular-nums;
  opacity: 0.7;
}

.step-index {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: hsl(var(--primary) / 15%);
  color: hsl(var(--primary));
  font-size: 10.5px;
  font-weight: 600;
}

/* 页面说明表 */
.page-table {
  overflow: hidden;
  border: 1px solid hsl(var(--border) / 60%);
  border-radius: 8px;
}

.page-row {
  display: grid;
  grid-template-columns: 140px 1fr;
  gap: 12px;
  padding: 8px 12px;
  font-size: 12.5px;
}

.page-row + .page-row {
  border-top: 1px solid hsl(var(--border) / 35%);
}

.page-row--head {
  background: hsl(var(--muted) / 40%);
  font-size: 11.5px;
  font-weight: 600;
  opacity: 0.7;
}

/* 技术栈 */
.stack-group + .stack-group {
  margin-top: 16px;
}

.stack-label {
  margin-bottom: 6px;
  font-size: 11.5px;
  font-weight: 600;
  letter-spacing: 0.03em;
  text-transform: uppercase;
  opacity: 0.42;
}

.stack-items {
  display: flex;
  flex-direction: column;
  gap: 1px;
  overflow: hidden;
  border: 1px solid hsl(var(--border) / 50%);
  border-radius: 7px;
}

.stack-item {
  display: grid;
  grid-template-columns: 148px 1fr;
  gap: 12px;
  padding: 7px 11px;
  background: hsl(var(--card));
  font-size: 12.5px;
  line-height: 1.65;
}

.stack-item + .stack-item {
  border-top: 1px solid hsl(var(--border) / 30%);
}

.stack-item code {
  font-size: 12px;
  font-weight: 600;
  color: hsl(var(--primary));
  opacity: 0.85;
}

.stack-item span {
  opacity: 0.6;
}

/* FAQ */
.faq-item {
  padding: 10px 12px;
  border: 1px solid hsl(var(--border) / 50%);
  border-radius: 7px;
  background: hsl(var(--card));
}

.doc-footer {
  margin-top: 36px;
  padding-top: 16px;
  border-top: 1px solid hsl(var(--border) / 60%);
  font-size: 11.5px;
  line-height: 1.8;
  opacity: 0.45;
}
</style>
