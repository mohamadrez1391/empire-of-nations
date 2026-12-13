import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
    plugins: [react()],
    server: {
        port: 5173,
        proxy: {
            '/api': {
                target: 'http://localhost:8000',
                changeOrigin: true,
            },
            '/ws': {
                target: 'ws://localhost:8000',
                ws: true,
            },
        },
    },
    build: {
        rollupOptions: {
            output: {
                manualChunks: {
                    'maplibre': ['maplibre-gl'],
                    'react-vendor': ['react', 'react-dom', 'react-router-dom'],
                    'i18n': ['i18next', 'react-i18next'],
                },
            },
        },
    },
})
