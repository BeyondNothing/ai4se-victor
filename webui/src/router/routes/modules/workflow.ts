import type { RouteRecordRaw } from 'vue-router';

import { $t } from '#/locales';

const routes: RouteRecordRaw[] = [
  {
    name: 'WorkflowBoard',
    path: '/board',
    component: () => import('#/views/workflow/board/index.vue'),
    meta: {
      icon: 'lucide:layout-dashboard',
      order: 1,
      title: $t('page.workflow.board'),
    },
  },
  {
    name: 'WorkflowRuleDirs',
    path: '/rule-dirs',
    component: () => import('#/views/workflow/rule-dirs/index.vue'),
    meta: {
      icon: 'lucide:book-open',
      order: 2,
      title: $t('page.workflow.ruleDirs'),
    },
  },
  {
    name: 'WorkflowMetrics',
    path: '/metrics',
    component: () => import('#/views/workflow/metrics/index.vue'),
    meta: {
      icon: 'lucide:bar-chart-3',
      order: 3,
      title: $t('page.workflow.metrics'),
    },
  },
  {
    name: 'WorkflowSettings',
    path: '/settings',
    component: () => import('#/views/workflow/settings/index.vue'),
    meta: {
      icon: 'lucide:settings',
      order: 4,
      title: $t('page.workflow.settings'),
    },
  },
  {
    name: 'WorkflowGuide',
    path: '/guide',
    component: () => import('#/views/workflow/guide/index.vue'),
    meta: {
      icon: 'lucide:book-open-text',
      order: 5,
      title: $t('page.workflow.guide'),
    },
  },
  {
    name: 'WorkflowWorkbench',
    path: '/workbench',
    component: () => import('#/views/workflow/workbench/index.vue'),
    meta: {
      affixTab: true,
      icon: 'lucide:workflow',
      order: 0,
      title: $t('page.workflow.workbench'),
    },
  },
];

export default routes;
