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
			'/api/v1/auth': {
				target: 'http://localhost:8001',
				changeOrigin: true,
				secure: false,
				cookieDomainRewrite: 'localhost',
				cookiePathRewrite: '/',
				configure: (proxy) => {
					proxy.on('error', (err) => {
						console.log('proxy error', err);
					});
					proxy.on('proxyRes', (proxyRes, req) => {
						if (req.url?.includes('/auth/')) {
							console.log('Auth proxy response headers:', proxyRes.headers);
						}
					});
				},
			},
			'/api/v1/users': {
				target: 'http://localhost:8001',
				changeOrigin: true,
				secure: false,
				cookieDomainRewrite: 'localhost',
			},
			'/internal': {
				target: 'http://localhost:8001',
				changeOrigin: true,
				secure: false,
			},
			'/api/v1/projects': {
				target: 'http://localhost:8002',
				changeOrigin: true,
			},
			'/api/v1/issues': {
				target: 'http://localhost:8002',
				changeOrigin: true,
				secure: false,
			},
		},
	},
});
