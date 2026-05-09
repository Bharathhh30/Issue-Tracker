import path from "path";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
	plugins: [react(), tailwindcss()],
	resolve: {
		alias: {
			"@": path.resolve(__dirname, "./src"),
		},
	},
	server: {
		port: 3000,
		cors: true,
		proxy: {
			'/api': {
				target: 'http://localhost:8000',
				changeOrigin: true,
				secure: false,
				cookieDomainRewrite: 'localhost',
				cookiePathRewrite: '/',
				configure: (proxy) => {
					proxy.on('error', (err) => {
						console.log('proxy error', err);
					});
				},
			},
		},
	},
});
