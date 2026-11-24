import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'

// 产物直接落到 FastAPI 的 static 目录：一个进程、一个端口同时提供 API 与页面。
const staticDir = fileURLToPath(new URL('../static', import.meta.url))
// 代理端口跟后端走同一个 PORT 环境变量，换环境不用改前端配置。
const backendPort = process.env.PORT || '8000'

export default defineConfig({
  base: '/static/',
  plugins: [vue(), tailwindcss()],
  build: {
    outDir: staticDir,
    emptyOutDir: true,
    assetsDir: 'assets',
  },
  server: {
    port: 5173,
    // 用 127.0.0.1 而非 localhost：新版 Node 会优先解析成 IPv6，后端只听 IPv4 时整站 502。
    proxy: {
      '/api': `http://127.0.0.1:${backendPort}`,
      '/health': `http://127.0.0.1:${backendPort}`,
    },
  },
})
