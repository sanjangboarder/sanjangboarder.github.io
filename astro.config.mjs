import fs from 'node:fs';
import path from 'node:path';
import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

function injectImgAttrs(html) {
  return html.replace(/<img\b([^>]*?)(\/?)>/gi, (match, attrs, selfClose) => {
    let next = attrs;
    if (!/\breferrerpolicy\s*=/i.test(next)) {
      next += ' referrerpolicy="no-referrer"';
    }
    if (!/\bloading\s*=/i.test(next)) {
      next += ' loading="lazy"';
    }
    return `<img${next}${selfClose}>`;
  });
}

function rehypeNoReferrerImages() {
  function walk(node) {
    if (!node || typeof node !== 'object') return;
    if (node.type === 'element' && node.tagName === 'img') {
      node.properties = node.properties || {};
      if (node.properties.referrerPolicy === undefined && node.properties.referrerpolicy === undefined) {
        node.properties.referrerPolicy = 'no-referrer';
      }
      if (node.properties.loading === undefined) {
        node.properties.loading = 'lazy';
      }
    } else if (node.type === 'raw' && typeof node.value === 'string' && /<img\b/i.test(node.value)) {
      node.value = injectImgAttrs(node.value);
    }
    if (Array.isArray(node.children)) {
      for (const child of node.children) {
        walk(child);
      }
    }
  }

  return (tree) => {
    walk(tree);
  };
}

function readHeadSnippet(filePath, maxBytes = 4096) {
  const fd = fs.openSync(filePath, 'r');
  try {
    const buffer = Buffer.alloc(maxBytes);
    const bytesRead = fs.readSync(fd, buffer, 0, maxBytes, 0);
    return buffer.toString('utf8', 0, bytesRead);
  } finally {
    fs.closeSync(fd);
  }
}

// https://astro.build/config
export default defineConfig({
  site: 'https://sanjangboarder.github.io',
  trailingSlash: 'always',
  markdown: {
    rehypePlugins: [rehypeNoReferrerImages],
  },
  integrations: [
    sitemap({
      filter: (page) => {
        const decoded = decodeURIComponent(new URL(page).pathname);
        if (decoded.startsWith('/posts/samples/')) {
          return false;
        }
        const htmlPath = path.join(process.cwd(), 'dist', decoded.replace(/^\/+/, ''), 'index.html');
        if (fs.existsSync(htmlPath)) {
          const head = readHeadSnippet(htmlPath, 4096);
          if (/<meta\s+name=["']robots["']\s+content=["'][^"']*noindex/i.test(head)) {
            return false;
          }
        }
        return true;
      },
    }),
  ],
});
