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
		proxy: {
			'/api/v1/auth': {
				target: 'http://localhost:8001',
				changeOrigin: true,
				cookieDomainRewrite: 'localhost',
			},
			'/api/v1/projects': {
				target: 'http://localhost:8002',
				changeOrigin: true,
			},
		},
	},
});
