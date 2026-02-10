import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    react(),
    tailwindcss(), 
  ],
  server: { // Added in order to enable hot reloading
    host: true,
    watch: {
      usePolling: true, 
      interval: 100,    
    },
  },
})