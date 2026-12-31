import fs from 'node:fs';
import path from 'node:path';
import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

function getGridCols(count) {
  if (count <= 1) return 1;
  if (count === 2 || count === 4) return 2;
  return 3;
}

function extractImagesFromImageOnlyP(node) {
  if (!node || node.type !== 'element' || node.tagName !== 'p' || !Array.isArray(node.children)) {
    return null;
  }
  const imgs = [];
  for (const child of node.children) {
    if (child && child.type === 'element' && child.tagName === 'img') {
      imgs.push(child);
    } else if (child && child.type === 'element' && child.tagName === 'br') {
      continue;
    } else if (child && child.type === 'text' && /^\s*$/.test(child.value || '')) {
      continue;
    } else {
      return null;
    }
  }
  return imgs.length > 0 ? imgs : null;
}

function annotateRawImageGrid(html) {
  return html.replace(
    /<div\s+class=(["'])image-grid\1(?![^>]*\bdata-img-count=)([^>]*)>([\s\S]*?)<\/div>/gi,
    (match, quote, rest, inner) => {
      const count = (inner.match(/<img\b/gi) || []).length;
      if (count < 1) return match;
      return `<div class=${quote}image-grid${quote} data-img-count="${count}" data-cols="${getGridCols(count)}"${rest}>${inner}</div>`;
    },
  );
}

function rehypeImageLayout() {
  return (tree) => {
    if (!tree || !Array.isArray(tree.children)) return;
    const children = tree.children;
    const nextChildren = [];
    let i = 0;

    while (i < children.length) {
      const child = children[i];
      if (child && child.type === 'raw' && typeof child.value === 'string' && /\bimage-grid\b/.test(child.value)) {
        child.value = annotateRawImageGrid(child.value);
        nextChildren.push(child);
        i += 1;
        continue;
      }

      const firstImgs = extractImagesFromImageOnlyP(child);
      if (firstImgs) {
        const imgs = [...firstImgs];
        const rawGroup = [child];
        let lastImgEnd = i + 1;
        let j = i + 1;

        while (j < children.length) {
          const next = children[j];
          if (next && next.type === 'text' && /^\s*$/.test(next.value || '')) {
            rawGroup.push(next);
            j += 1;
            continue;
          }
          const nextImgs = extractImagesFromImageOnlyP(next);
          if (nextImgs) {
            imgs.push(...nextImgs);
            rawGroup.push(next);
            lastImgEnd = j + 1;
            j += 1;
            continue;
          }
          break;
        }

        if (imgs.length >= 2) {
          nextChildren.push({
            type: 'element',
            tagName: 'div',
            properties: {
              className: ['image-grid'],
              'data-img-count': String(imgs.length),
              'data-cols': String(getGridCols(imgs.length)),
            },
            children: imgs,
          });
          i = lastImgEnd;
          continue;
        }

        nextChildren.push(child);
        i += 1;
        continue;
      }

      nextChildren.push(child);
      i += 1;
    }

    tree.children = nextChildren;
  };
}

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

function readHeadSnippet(filePath, maxBytes = 16384) {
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
  site: 'https://sanjangboarder.com',
  trailingSlash: 'always',
  markdown: {
    rehypePlugins: [rehypeImageLayout, rehypeNoReferrerImages],
  },
  integrations: [
    sitemap({
      filter: (page) => {
        const decoded = decodeURIComponent(new URL(page).pathname);
        if (decoded.startsWith('/posts/samples/') || decoded.toLowerCase().startsWith('/categories/sample/')) {
          return false;
        }
        const htmlPath = path.join(process.cwd(), 'dist', decoded.replace(/^\/+/, ''), 'index.html');
        if (fs.existsSync(htmlPath)) {
          const head = readHeadSnippet(htmlPath, 16384);
          if (/<meta\s+name=["']robots["']\s+content=["'][^"']*noindex/i.test(head)) {
            return false;
          }
        }
        return true;
      },
    }),
  ],
});
