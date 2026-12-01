<script lang="ts" setup>
import { computed, onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';

import { Page } from '@vben/common-ui';
import { IconifyIcon } from '@vben/icons';

import { Button, Empty, Input, Segmented, Tag, message } from 'ant-design-vue';

import type { BoardTaskItem, TaskPriorityBoard } from '#/api/workflow';
import { workflowApi } from '#/api/workflow';

const router = useRouter();

type BucketKey = 'stuck' | 'awaiting' | 'ready' | 'running' | 'other';

const loading = ref(false);
const board = ref<TaskPriorityBoard | null>(null);
const keyword = ref('');
const viewMode = ref<'all' | BucketKey>('all');
/** 节点中文名，由 /api/workflow/nodes 提供 */
const nodeNames = ref<Record<string, string>>({});
const nodeOrder = ref<string[]>([]);

const BUCKETS: Array<{
  key: BucketKey;
  title: string;
  color: string;
}> = [
  { key: 'stuck', title: '卡住', color: 'error' },
  { key: 'awaiting', title: '待确认', color: 'warning' },
  { key: 'ready', title: '可发布', color: 'success' },
  { key: 'running', title: '运行中', color: 'processing' },
  { key: 'other', title: '其他', color: 'default' },
];

/** 带所属堆信息的任务项 */
type BoardRow = BoardTaskItem & { bucket: BucketKey };

/** 扁平任务列表（全部视图与单状态视图共用） */
const visibleTasks = computed<BoardRow[]>(() => {
  const source = board.value;
  if (!source) return [];
  const kw = keyword.value.trim().toLowerCase();
  const keys: BucketKey[] =
    viewMode.value === 'all'
      ? ['stuck', 'awaiting', 'running', 'ready', 'other']
      : [viewMode.value];

  const items: BoardRow[] = [];
  for (const key of keys) {
    for (const item of source.buckets[key] || []) {
      if (kw) {
        const hay = `${item.project_name} ${item.task_name}`.toLowerCase();
        if (!hay.includes(kw)) continue;
      }
      items.push({ ...item, bucket: key });
    }
  }
  // 卡住/运行中优先，其余按更新时间倒序
  const rank: Record<BucketKey, number> = {
    stuck: 0,
    running: 1,
    awaiting: 2,
    ready: 3,
    other: 4,
  };
  return items.sort((a, b) => {
    const ra = rank[a.bucket] ?? 9;
    const rb = rank[b.bucket] ?? 9;
    if (ra !== rb) return ra - rb;
    return (b.updated_at || '').localeCompare(a.updated_at || '');
  });
});

const totals = computed(() => {
  const counts = board.value?.counts || {};
  return BUCKETS.reduce(
    (acc, b) => ({ ...acc, [b.key]: counts[b.key] || 0 }),
    {} as Record<BucketKey, number>,
  );
});

const totalTasks = computed(() =>
  Object.values(totals.value).reduce((sum, n) => sum + n, 0),
);

const runningCount = computed(() => totals.value.running || 0);

function bucketColor(item: BoardRow) {
  return BUCKETS.find((b) => b.key === item.bucket)?.color ?? 'default';
}

function bucketTitle(item: BoardRow) {
  return BUCKETS.find((b) => b.key === item.bucket)?.title ?? '—';
}

function statusText(item: BoardTaskItem) {
  const map: Record<string, string> = {
    queued: '排队',
    running: '运行中',
    cancelling: '取消中',
    failed: '失败',
    cancelled: '已取消',
    interrupted: '中断',
    completed: '完成',
  };
  return map[item.run_status] || item.run_status || '未执行';
}

function qaText(status: string) {
  const map: Record<string, string> = {
    approved: 'QA 通过',
    pending: 'QA 待审',
    missing: '无用例',
  };
  return map[status] || status || '—';
}

/** 节点中文名（fallback 到 ID） */
function nodeName(nodeId: string) {
  if (!nodeId) return '';
  return nodeNames.value[nodeId] || nodeId;
}

/** 当前进行中的节点：run 在跑时取 current_node，否则取最后完成的节点的下一个 */
function activeNode(item: BoardTaskItem) {
  const done = new Set(item.completed_nodes || []);
  // 提交节点已完成 = 整条流程走完，不再提示下一步
  if (done.has('commit_code')) return '';
  if (item.current_node && ['running', 'queued', 'cancelling'].includes(item.run_status)) {
    return nodeName(item.current_node);
  }
  const next = nodeOrder.value.find((id) => !done.has(id));
  return next ? nodeName(next) : '';
}

/** 流程是否已全部走完 */
function isAllDone(item: BoardTaskItem) {
  return (item.completed_nodes || []).includes('commit_code');
}

/** 相对时间：刚刚 / 3 分钟前 / 2 小时前 */
function relativeTime(iso: string) {
  if (!iso) return '';
  const ts = Date.parse(iso);
  if (Number.isNaN(ts)) return '';
  const diff = Date.now() - ts;
  if (diff < 60_000) return '刚刚';
  if (diff < 3_600_000) return `${Math.floor(diff / 60_000)} 分钟前`;
  if (diff < 86_400_000) return `${Math.floor(diff / 3_600_000)} 小时前`;
  return `${Math.floor(diff / 86_400_000)} 天前`;
}

/** 跳到操作台的该任务详情（默认落在流水线） */
function openPipeline(item: BoardTaskItem) {
  router.push({
    path: '/workbench',
    query: {
      project_id: item.project_id,
      task_id: item.task_id,
      tab: 'pipeline',
    },
  });
}

async function loadBoard() {
  loading.value = true;
  try {
    board.value = await workflowApi.getTaskBoard();
  } catch (e) {
    message.error(String(e));
    board.value = null;
  } finally {
    loading.value = false;
  }
}

async function loadNodes() {
  try {
    const data = await workflowApi.getNodes();
    const map: Record<string, string> = {};
    for (const n of data.nodes || []) map[n.id] = n.name;
    nodeNames.value = map;
    nodeOrder.value = (data.nodes || []).map((n) => n.id);
  } catch {
    nodeNames.value = {};
    nodeOrder.value = [];
  }
}

onMounted(async () => {
  await Promise.all([loadNodes(), loadBoard()]);
});
</script>

<template>
  <Page auto-content-height content-class="p-0">
    <div class="flex h-full min-h-0 flex-col gap-3 overflow-y-auto p-4">
      <header class="flex flex-wrap items-center gap-3">
        <div class="flex items-center gap-2">
          <IconifyIcon class="size-4 opacity-50" icon="lucide:layout-dashboard" />
          <span class="text-sm font-semibold">任务进度看板</span>
          <Tag class="m-0">{{ totalTasks }} 个任务</Tag>
          <Tag v-if="runningCount" color="processing" class="m-0">
            {{ runningCount }} 个运行中
          </Tag>
        </div>
        <Input
          v-model:value="keyword"
          allow-clear
          class="w-[220px]"
          placeholder="搜索项目或任务"
          size="small"
        />
        <Segmented
          v-model:value="viewMode"
          :options="[
            { label: `全部 ${totalTasks}`, value: 'all' },
            ...BUCKETS.map((b) => ({
              label: `${b.title} ${totals[b.key] || 0}`,
              value: b.key,
            })),
          ]"
          size="small"
        />
        <Button :loading="loading" class="ml-auto" size="small" @click="loadBoard">
          <IconifyIcon class="mr-1" icon="lucide:refresh-cw" />
          刷新
        </Button>
      </header>

      <div v-if="loading && !board" class="py-16 text-center text-xs opacity-50">
        加载中…
      </div>

      <Empty
        v-else-if="!visibleTasks.length"
        class="my-auto"
        description="没有匹配的任务"
        :image-style="{ height: 48 }"
      />

      <div v-else class="task-grid">
        <article
          v-for="item in visibleTasks"
          :key="`${item.project_id}-${item.task_id}`"
          class="task-card"
        >
          <!-- 标题行：项目 / 任务 / 状态 -->
          <div class="flex items-start justify-between gap-2">
            <div class="min-w-0">
              <div class="truncate text-[11px] opacity-45">{{ item.project_name }}</div>
              <div class="truncate text-sm font-semibold">{{ item.task_name }}</div>
            </div>
            <Tag :color="bucketColor(item)" class="m-0 shrink-0">
              {{ bucketTitle(item) }}
            </Tag>
          </div>

          <!-- 节点进度条：一格一个节点 -->
          <div class="mt-2.5">
            <div class="mb-1 flex items-center justify-between text-[10.5px]">
              <span class="opacity-50">
                节点 {{ item.done_count }}/{{ item.total_nodes }}
              </span>
              <span class="opacity-45">{{ item.progress_percent }}%</span>
            </div>
            <div class="node-bar">
              <span
                v-for="nodeId in nodeOrder"
                :key="nodeId"
                :class="[
                  'node-bar__seg',
                  item.completed_nodes?.includes(nodeId) ? 'node-bar__seg--done' : '',
                  nodeId === item.current_node ? 'node-bar__seg--current' : '',
                ]"
                :title="nodeName(nodeId)"
              />
            </div>
          </div>

          <!-- 当前节点 / 卡点 -->
          <div class="mt-2 flex flex-wrap items-center gap-x-2 gap-y-1 text-[11px]">
            <template v-if="item.stuck_node && ['failed', 'cancelled', 'interrupted'].includes(item.run_status)">
              <span class="text-rose-500">
                卡在「{{ nodeName(item.stuck_node) }}」
              </span>
            </template>
            <template v-else-if="activeNode(item)">
              <span class="opacity-55">
                {{
                  ['running', 'queued', 'cancelling'].includes(item.run_status)
                    ? '进行中'
                    : '下一步'
                }}：{{ activeNode(item) }}
              </span>
            </template>
            <template v-else-if="item.run_status === 'completed' || isAllDone(item)">
              <span class="text-emerald-600 dark:text-emerald-400">全部节点完成</span>
            </template>
            <span v-else class="opacity-35">尚未执行</span>
          </div>

          <!-- 元信息：状态 / QA / 置信度 / 时间 -->
          <div class="mt-2 flex items-end justify-between gap-2">
            <div class="flex min-w-0 flex-wrap items-center gap-x-2 gap-y-1 text-[10.5px] opacity-50">
              <span>{{ statusText(item) }}</span>
              <span>·</span>
              <span>{{ qaText(item.qa_status) }}</span>
              <template v-if="item.confidence != null">
                <span>·</span>
                <span>置信 {{ Number(item.confidence).toFixed(2) }}</span>
              </template>
              <template v-if="item.updated_at">
                <span>·</span>
                <span>{{ relativeTime(item.updated_at) }}</span>
              </template>
            </div>

            <Button
              class="shrink-0"
              size="small"
              type="link"
              @click="openPipeline(item)"
            >
              详情
              <IconifyIcon class="ml-0.5" icon="lucide:arrow-right" />
            </Button>
          </div>
        </article>
      </div>
    </div>
  </Page>
</template>

<style scoped>
.task-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 10px;
}

.task-card {
  border: 1px solid hsl(var(--border) / 60%);
  border-radius: 9px;
  padding: 10px 12px;
  background: hsl(var(--card));
  transition: border-color 0.15s;
}

.task-card:hover {
  border-color: hsl(var(--primary) / 40%);
}

/* 节点进度条：每个节点一格 */
.node-bar {
  display: flex;
  gap: 2px;
  height: 5px;
}

.node-bar__seg {
  flex: 1;
  border-radius: 2px;
  background: hsl(var(--muted));
}

.node-bar__seg--done {
  background: hsl(160 84% 39%);
}

.node-bar__seg--current {
  background: hsl(199 89% 48%);
  animation: node-pulse 1.4s ease-in-out infinite;
}

@keyframes node-pulse {
  0%,
  100% {
    opacity: 1;
  }

  50% {
    opacity: 0.45;
  }
}
</style>
