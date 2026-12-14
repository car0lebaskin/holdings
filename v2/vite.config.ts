import {defineConfig} from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins:[react()],
  server:{host:'0.0.0.0'},
  build:{rollupOptions:{
    input:['index.html','landing.html'],
    output:{manualChunks(id){
      if(id.includes('/node_modules/@supabase/')) return 'supabase';
    }}
  }}
});
