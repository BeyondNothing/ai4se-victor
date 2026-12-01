import DOMPurify from 'dompurify';
import hljs from 'highlight.js/lib/common';
import { marked } from 'marked';

/**
 * Markdown 渲染：
 * - 代码块用 highlight.js 做语法高亮（DOMPurify 放行 hljs 需要的 class）
 * - mermaid 代码块先渲染成占位容器，挂载后再异步画图（见 renderMermaidBlocks）
 */

const MERMAID_LANG = 'mermaid';

marked.setOptions({
  gfm: true,
  breaks: true,
});

marked.use({
  renderer: {
    code({ text, lang }) {
      const language = (lang || '').trim().split(/\s+/)[0]?.toLowerCase() || '';

      // mermaid 不预渲染成 SVG：交给挂载后的异步渲染，避免每次重新 parse 文档
      if (language === MERMAID_LANG) {
        return `<div class="md-mermaid" data-source="${encodeURIComponent(text)}"></div>`;
      }

      const known = language && hljs.getLanguage(language);
      const highlighted = known
        ? hljs.highlight(text, { language, ignoreIllegals: true }).value
        : hljs.highlightAuto(text).value;

      const langLabel = language ? `<span class="md-code-lang">${language}</span>` : '';
      const cls = known ? `hljs language-${language}` : 'hljs';
      return `<div class="md-code-block">${langLabel}<pre><code class="${cls}">${highlighted}</code></pre></div>`;
    },
  },
});

const PURIFY_OPTIONS = {
  USE_PROFILES: { html: true, svg: true },
  ADD_ATTR: ['data-source', 'target', 'rel'],
};

export function renderMarkdown(source: string): string {
  const raw = marked.parse(source || '', { async: false }) as string;
  return DOMPurify.sanitize(raw, PURIFY_OPTIONS);
}

let mermaidReady: Promise<typeof import('mermaid').default> | null = null;

async function loadMermaid() {
  if (!mermaidReady) {
    mermaidReady = import('mermaid').then((mod) => {
      const mermaid = mod.default;
      mermaid.initialize({
        startOnLoad: false,
        theme: 'dark',
        securityLevel: 'loose',
        fontFamily: 'inherit',
        flowchart: { useMaxWidth: true, htmlLabels: true },
        sequence: { useMaxWidth: true },
        gantt: { useMaxWidth: true },
      });
      return mermaid;
    });
  }
  return mermaidReady;
}

let mermaidSeq = 0;

/**
 * 把容器里所有 .md-mermaid 占位渲染成 SVG。
 * v-html 之后调用；失败时降级显示原始源码，不抛异常。
 */
export async function renderMermaidBlocks(root: HTMLElement | null | undefined): Promise<void> {
  if (!root) return;
  const nodes = root.querySelectorAll<HTMLElement>('.md-mermaid');
  if (!nodes.length) return;

  const mermaid = await loadMermaid();

  for (const node of nodes) {
    if (node.dataset.rendered === '1') continue;
    const source = decodeURIComponent(node.dataset.source || '');
    if (!source.trim()) continue;

    try {
      mermaidSeq += 1;
      const { svg } = await mermaid.render(`md-mermaid-${mermaidSeq}`, source);
      node.innerHTML = svg;
      node.dataset.rendered = '1';
    } catch {
      node.innerHTML = `<pre class="md-mermaid-error">${DOMPurify.sanitize(source)}</pre>`;
      node.dataset.rendered = '1';
    }
  }
}
