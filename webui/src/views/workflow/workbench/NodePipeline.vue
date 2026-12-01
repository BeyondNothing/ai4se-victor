<script lang="ts" setup>
import { computed } from 'vue';

import { IconifyIcon } from '@vben/icons';

export interface PipelineNode {
  id: string;
  name: string;
  status: string;
  artifact: string;
}

const props = defineProps<{
  nodes: PipelineNode[];
  selectedId?: string;
  disabled?: boolean;
}>();

const emit = defineEmits<{
  select: [nodeId: string];
}>();

const STATUS_META: Record<
  string,
  { label: string; icon: string; circle: string }
> = {
  completed: {
    label: '已完成',
    icon: 'lucide:check',
    circle: 'bg-emerald-500 border-emerald-500 text-white',
  },
  running: {
    label: '运行中',
    icon: 'lucide:loader',
    circle: 'bg-sky-500 border-sky-500 text-white',
  },
  failed: {
    label: '失败',
    icon: 'lucide:x',
    circle: 'bg-rose-500 border-rose-500 text-white',
  },
  skipped: {
    label: '跳过',
    icon: 'lucide:minus',
    circle: 'bg-amber-400/80 border-amber-400 text-white',
  },
  queued: {
    label: '未开始',
    icon: '',
    circle: 'bg-transparent border-border text-muted-foreground',
  },
};

function meta(status: string) {
  return STATUS_META[status] || STATUS_META.queued!;
}

const progress = computed(() => {
  const total = props.nodes.length || 1;
  const done = props.nodes.filter((n) => n.status === 'completed').length;
  return Math.round((done / total) * 100);
});

const doneCount = computed(
  () => props.nodes.filter((n) => n.status === 'completed').length,
);

/**
 * 两行节点列数一致，第二行首位节点与第一行首位对齐。
 * 折返折线画在网格外（左侧留白），不占任何格子。
 */
const layout = computed(() => {
  const items = props.nodes.map((node, index) => ({ ...node, index }));
  if (items.length <= 4) {
    return { first: items, second: [] as typeof items, cols: items.length || 1 };
  }
  const cols = Math.ceil(items.length / 2);
  return {
    first: items.slice(0, cols),
    second: items.slice(cols),
    cols,
  };
});

const hasSecondRow = computed(() => layout.value.second.length > 0);

function onSelect(nodeId: string) {
  if (props.disabled) return;
  emit('select', nodeId);
}
</script>

<template>
  <div class="node-pipeline">
    <div class="mb-4 flex flex-wrap items-center gap-3 text-xs">
      <div class="h-1.5 w-40 overflow-hidden rounded-full bg-muted">
        <div
          class="h-full rounded-full bg-emerald-500 transition-all duration-500"
          :style="{ width: `${progress}%` }"
        />
      </div>
      <span class="font-medium">{{ doneCount }}/{{ nodes.length }}</span>
      <span class="opacity-45">已完成 {{ progress }}%</span>
    </div>

    <div
      class="node-flow"
      :style="{ '--node-cols': layout.cols }"
    >
      <div class="node-row">
        <div
          v-for="node in layout.first"
          :key="node.id"
          :class="['node-slot', node.status === 'completed' ? 'node-slot--done' : '']"
        >
          <button
            :class="[
              'node-step',
              node.id === selectedId ? 'node-step--active' : '',
              node.status === 'running' ? 'node-step--running' : '',
            ]"
            :disabled="disabled"
            type="button"
            @click="onSelect(node.id)"
          >
            <span :class="['node-step__circle', meta(node.status).circle]">
              <IconifyIcon
                v-if="meta(node.status).icon"
                :class="['size-6', node.status === 'running' ? 'animate-spin' : '']"
                :icon="meta(node.status).icon"
              />
              <span v-else class="node-step__no">{{ node.index + 1 }}</span>
            </span>
            <span class="node-step__name">{{ node.name }}</span>
            <span class="node-step__status">{{ meta(node.status).label }}</span>
          </button>
        </div>
      </div>

      <div v-if="hasSecondRow" class="node-row node-row--second">
        <div
          v-for="(node, idx) in layout.second"
          :key="node.id"
          :class="['node-slot', node.status === 'completed' ? 'node-slot--done' : '']"
        >
          <!-- 折返折线：首格左侧留白区内，竖线落下 + 横线向右 -->
          <span v-if="idx === 0" class="wrap-corner" aria-hidden="true" />

          <button
            :class="[
              'node-step',
              node.id === selectedId ? 'node-step--active' : '',
              node.status === 'running' ? 'node-step--running' : '',
            ]"
            :disabled="disabled"
            type="button"
            @click="onSelect(node.id)"
          >
            <span :class="['node-step__circle', meta(node.status).circle]">
              <IconifyIcon
                v-if="meta(node.status).icon"
                :class="['size-6', node.status === 'running' ? 'animate-spin' : '']"
                :icon="meta(node.status).icon"
              />
              <span v-else class="node-step__no">{{ node.index + 1 }}</span>
            </span>
            <span class="node-step__name">{{ node.name }}</span>
            <span class="node-step__status">{{ meta(node.status).label }}</span>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* 不滚动：两行共用 --node-cols 列数，等分宽度后逐列对齐。
   左侧留白 34px 给折返折线，与节点间连线空隙同宽 */
.node-flow {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 2px 2px 4px 34px;
}

.node-row {
  position: relative;
  display: grid;
  grid-template-columns: repeat(var(--node-cols, 1), minmax(0, 1fr));
  align-items: flex-start;
  width: 100%;
}

.node-slot {
  position: relative;
  display: flex;
  justify-content: center;
  min-width: 0;
}

.node-step {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  width: 100%;
  padding: 4px 2px;
  background: transparent;
  border: none;
  cursor: pointer;
}

.node-step:disabled {
  cursor: default;
  opacity: 0.7;
}

.node-step__circle {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 52px;
  height: 52px;
  border: 2px solid;
  border-radius: 50%;
  font-size: 15px;
  font-weight: 600;
  transition:
    transform 0.15s,
    box-shadow 0.15s;
}

.node-step:hover:not(:disabled) .node-step__circle {
  transform: scale(1.06);
  box-shadow: 0 0 0 4px hsl(var(--primary) / 12%);
}

.node-step--active .node-step__circle {
  box-shadow:
    0 0 0 3px hsl(var(--background)),
    0 0 0 6px hsl(var(--primary) / 55%);
}

.node-step--running .node-step__circle {
  box-shadow: 0 0 0 4px hsl(199 89% 48% / 25%);
}

.node-step__no {
  font-variant-numeric: tabular-nums;
  opacity: 0.45;
}

.node-step__name {
  display: -webkit-box;
  width: 100%;
  overflow: hidden;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  font-size: 11.5px;
  font-weight: 500;
  line-height: 1.35;
  text-align: center;
  word-break: break-word;
}

.node-step--active .node-step__name {
  color: hsl(var(--primary));
  font-weight: 600;
}

.node-step__status {
  font-size: 10px;
  line-height: 1;
  opacity: 0.45;
}

/* 连接线：铺满整段，两端用较大的透明区避开圆
   圆半径 26，留 34px 透明 → 线只在两圆之间那段可见 */
.node-slot::after {
  --link-color: hsl(var(--border));

  content: '';
  position: absolute;
  top: 30px;
  left: 50%;
  width: 100%;
  height: 2px;
  background: linear-gradient(
    to right,
    transparent 0,
    transparent 34px,
    var(--link-color) 34px,
    var(--link-color) calc(100% - 34px),
    transparent calc(100% - 34px)
  );
}

/* 行末不画线（后面接折返或结束） */
.node-slot:last-child::after {
  display: none;
}

/* 本节点已完成，则指向下一节点的这段线变绿 */
.node-slot--done::after {
  --link-color: hsl(160 84% 39%);
}

/* 折返折线：竖线在首格左侧留白区（网格外），横线向右接到首节点前
   右端空隙与节点间连线一致：圆半径 26 + 空隙 8 = 34 */
.wrap-corner {
  position: absolute;
  inset: 0;
  pointer-events: none;
}

/* 竖线：留白区中线（首格左缘再往左 17px） */
/* 竖线：留白区中线（首格左缘再往左 17px），长度收短，只到横线处 */
.wrap-corner::before {
  content: '';
  position: absolute;
  top: 6px;
  left: -17px;
  width: 2px;
  height: 24px;
  background: hsl(var(--border));
}

/* 横线：从竖线向右，止于「圆心 - 34px」 */
.wrap-corner::after {
  content: '';
  position: absolute;
  top: 30px;
  left: -17px;
  width: calc(50% - 17px);
  height: 2px;
  background: hsl(var(--border));
}
</style>
